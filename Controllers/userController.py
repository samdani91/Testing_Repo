from fastapi import HTTPException
import Config.dbConfig as db
from Models.User import UserCreate, UserUpdate, UserResponse
from bson import ObjectId
from datetime import datetime, timezone
import httpx
import asyncio

# ---------------------------
# Circuit Breaker Implementation
# ---------------------------
class CircuitBreakerStates:
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

class CircuitBreaker:
    def __init__(self, service_name: str, timeout: int = 5):
        self.service_name = service_name
        self.state = CircuitBreakerStates.CLOSED
        self.failure_count = 0
        self.failure_threshold = 3
        self.reset_after = 30  # seconds
        self.timeout = timeout
        self.last_failure_time = None

    async def execute(self, request_fn):
        if self.state == CircuitBreakerStates.OPEN:
            if (datetime.now(timezone.utc) - self.last_failure_time).total_seconds() > self.reset_after:
                self.state = CircuitBreakerStates.HALF_OPEN
            else:
                print(f"❌ {self.service_name} service circuit breaker is OPEN")
                raise HTTPException(status_code=503, detail=f"{self.service_name} service circuit breaker is {self.state}")

        try:
            response = await request_fn()
            if self.state == CircuitBreakerStates.HALF_OPEN:
                self.state = CircuitBreakerStates.CLOSED
                self.failure_count = 0
            return response
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = datetime.now(timezone.utc)
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitBreakerStates.OPEN
            raise e

# Circuit breaker instance for LoanService
loan_service_breaker = CircuitBreaker("LoanService")


# ---------------------------
# Helper to convert Mongo documents
# ---------------------------
def user_helper(user) -> dict:
    return {
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "created_at": user["created_at"],
        "updated_at": user["updated_at"],
    }

async def create_user(user: UserCreate):
    try:
        doc = user.model_dump()
        doc["created_at"] = datetime.now(timezone.utc)
        doc["updated_at"] = datetime.now(timezone.utc)

        result = await db.users_collection.insert_one(doc)
        new_user = await db.users_collection.find_one({"_id": result.inserted_id})

        return user_helper(new_user)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating user: {str(e)}")

async def get_user_by_id(user_id: str):
    try:
        user = await db.users_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user_helper(user)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching user: {str(e)}")

async def update_user(user_id: str, data: UserUpdate):
    try:
        update_data = {k: v for k, v in data.model_dump().items() if v is not None}
        update_data["updated_at"] = datetime.now(timezone.utc)
        result = await db.users_collection.update_one({"_id": ObjectId(user_id)}, {"$set": update_data})
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        updated_user = await db.users_collection.find_one({"_id": ObjectId(user_id)})
        return user_helper(updated_user)
    except Exception as e:
        raise HTTPException(status_code=500,detail=f"Error updating user:{str(e)}")

async def get_active_users():
    async def fetch_active_loans():
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get("http://localhost:8083/api/loans/active-users")
            resp.raise_for_status()
            return resp.json()

    try:
        active_loans = await loan_service_breaker.execute(fetch_active_loans)
        active_users = []

        # Take first 5 loans as in original code
        for loan in active_loans[:5]:
            user = await db.users_collection.find_one({"_id": ObjectId(loan["_id"])})
            if user:
                active_users.append({
                    "user_id": loan["_id"],
                    "name": user["name"],
                    "books_borrowed": loan.get("books_borrowed", 0),
                    "current_borrows": loan.get("books_borrowed", 0)
                })

        return active_users

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=500, detail=f"Loan service error: {str(e)}")
    except HTTPException as e:
        # Circuit breaker open
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching active users: {str(e)}")

async def count_users():
    try:
        count = await db.users_collection.count_documents({})
        return {"count": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error counting users: {str(e)}")
