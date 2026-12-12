import csv

from fastapi import FastAPI, HTTPException, Query, status

app = FastAPI()

def readCSV(file_path):   
    data = []
    with open(file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            data.append(row)
    return data

# Save the updated enrollments back to CSV
def save_enrollments_to_csv(enrollments_list):
    with open('./enrollments.csv', mode='w', newline='', encoding='utf-8') as file:
        fieldnames = ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(enrollments_list)

def save_enrollment_to_csv(enrollment):
    file_path = './enrollments.csv'
    # Read existing values first
    with open(file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

    # Append the new record at the end
    with open(file_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writerow(enrollment)

def generate_unique_id(enrollments=readCSV('./enrollments.csv')):
    existing_ids = {int(r["enrollment_id"]) for r in enrollments}
    if not existing_ids:
        new_id = 1
    else:
        new_id = max(existing_ids) + 1
    return new_id

def is_email_duplicate(email, enrollments=readCSV('./enrollments.csv')):
    for r in enrollments:
        if r["email"] == email:
            return True
    return False

def validate_enrollment_data(data):
    required_fields = ["student_name", "email", "course", "fee_paid"]
    for field in required_fields:
        if field not in data:
            raise HTTPException(status_code=400, detail=f"Missing required field: {field}")

    # Validate fee_paid is a number
    try:
        data["fee_paid"] = float(data["fee_paid"])
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid fee_paid value. Must be a number.")    

"""
1. GET /enrollments
   Return all enrollments.
   Optional query parameters:
   - course: filter by course name
   - status: filter by enrollment status
   - search: partial match on student_name, case-insensitive
   Multiple filters must work together (AND logic).
   Example: GET /enrollments?course=FastAPI&status=Active
"""
@app.get("/enrollments")
def get_enrollments(
    course: str = Query(None),
    status: str = Query(None),
    search: str = Query(None)
):
    filtered_enrollments = readCSV('./enrollments.csv')

    if course:
        filtered_enrollments = [r for r in filtered_enrollments if r["course"] == course]

    if status:
        filtered_enrollments = [r for r in filtered_enrollments if r["status"] == status]

    if search:
        search = search.lower()
        filtered_enrollments = [r for r in filtered_enrollments if search in r["student_name"].lower()]

    return filtered_enrollments

"""
2. GET /enrollments/{enrollment_id}
   Return one enrollment by ID.
   Return 404 if not found.
"""
@app.get("/enrollments/{enrollment_id}")
def get_enrollment(enrollment_id: int):
    for r in readCSV('./enrollments.csv'):
        if int(r["enrollment_id"]) == enrollment_id:
            return r
    raise HTTPException(status_code=404, detail="Enrollment not found")

"""
3. POST /enrollments
   Create a new enrollment and save it to enrollments.csv.
   Generate a unique enrollment_id on the server.
   Input example:
   {"student_name":"Divya","email":"divya@example.com","course":"FastAPI","fee_paid":5000}
   Return 201 Created with the complete new record.
   Return 409 Conflict for a duplicate email.
"""
@app.post("/enrollments", status_code=status.HTTP_201_CREATED)
def create_enrollment(enrollment_data: dict):
    # Validate the input data
    validate_enrollment_data(enrollment_data)
    enrollments = readCSV('./enrollments.csv')  
    # Check for duplicate email
    if is_email_duplicate(enrollment_data["email"], enrollments):
        raise HTTPException(status_code=409, detail="Duplicate email. Enrollment already exists.")

    # Generate a unique enrollment_id
    enrollment_data["enrollment_id"] = generate_unique_id(enrollments)
    print("Generated enrollment ID:", enrollment_data["enrollment_id"])  # Debugging line   
    print("Final enrollment data to save:", enrollment_data)  # Debugging line
    # Save the new enrollment to CSV
    ile_path = './enrollments.csv'
    # Read existing values first
    with open(file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames

    # Append the new record at the end
    with open(file_path, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writerow(enrollment)
    return enrollment_data

"""
4. PUT /enrollments/{enrollment_id}
   Replace all editable fields of an existing enrollment.
   Require student_name, email, course, fee_paid, and status in the body.
   Preserve enrollment_id. Apply all validation and business rules.
   Example:
   {"student_name":"Divya R","email":"divya@example.com","course":"FastAPI","fee_paid":10000,"status":"Completed"}
   Return 200 OK; 404 if the ID does not exist.

"""
@app.put("/enrollments/{enrollment_id}")
def put_enrollment(enrollment_id: int, updated_data: dict):

    # Required fields for PUT
    required_fields = [
        "student_name",
        "email",
        "course",
        "fee_paid",
        "status"
    ]

    # Ensure all required fields are provided
    missing = [field for field in required_fields if field not in updated_data]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required fields: {', '.join(missing)}"
        )

    # Validate business rules
    validate_enrollment_data(updated_data)

    enrollments = readCSV("./enrollments.csv")

    # Find enrollment
    for enrollment in enrollments:

        if int(enrollment["enrollment_id"]) == enrollment_id:

            # Check duplicate email except for current record
            if (
                enrollment["email"] != updated_data["email"]
                and is_email_duplicate(updated_data["email"], enrollments)
            ):
                raise HTTPException(
                    status_code=409,
                    detail="Duplicate email. Enrollment already exists."
                )

            # Replace all editable fields
            enrollment["student_name"] = updated_data["student_name"]
            enrollment["email"] = updated_data["email"]
            enrollment["course"] = updated_data["course"]
            enrollment["fee_paid"] = updated_data["fee_paid"]
            enrollment["status"] = updated_data["status"]

            # Preserve enrollment_id
            enrollment["enrollment_id"] = enrollment_id

            # Save updated data
            save_enrollments_to_csv(enrollments)

            return enrollment

    raise HTTPException(
        status_code=404,
        detail="Enrollment not found"
    )

"""
5. PATCH /enrollments/{enrollment_id}
   Update only the fields provided. Unspecified fields must remain unchanged.
   Example: {"fee_paid":10000,"status":"Completed"}
   A patch that changes course must validate the existing or newly supplied fee_paid against the NEW course fee.
   Return 200 OK, or 404 if not found.
"""
@app.patch("/enrollments/{enrollment_id}")
def patch_enrollment(enrollment_id: int, updated_data: dict):
    enrollments = readCSV('./enrollments.csv')
    # Find the existing enrollment
    for r in enrollments:
        if int(r["enrollment_id"]) == enrollment_id:
            # Check for duplicate email (if email is being updated)
            if "email" in updated_data and r["email"] != updated_data["email"] and is_email_duplicate(updated_data["email"]):
                raise HTTPException(status_code=409, detail="Duplicate email. Enrollment already exists.")

            # Update only the provided fields
            r.update(updated_data)

            # Save the updated enrollment back to CSV
            save_enrollments_to_csv(enrollments)

            return r

    raise HTTPException(status_code=404, detail="Enrollment not found") 

"""
6. DELETE /enrollments/{enrollment_id}
   Permanently delete the row from enrollments.csv.
   Return 204 No Content, or 404 if not found.
"""
@app.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enrollment(enrollment_id: int):
    enrollments = readCSV('./enrollments.csv')
    for r in enrollments:
        if int(r["enrollment_id"]) == enrollment_id:
            enrollments = [e for e in enrollments if int(e["enrollment_id"]) != enrollment_id]

            # Save the updated enrollments back to CSV
            save_enrollments_to_csv(enrollments)
            return

    raise HTTPException(status_code=404, detail="Enrollment not found")
