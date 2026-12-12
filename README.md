TESTLEAF | COHORT 2 | FASTAPI HOMEWORK ASSIGNMENT
================================================

TITLE: Build Two REST APIs Using FastAPI and CSV Files

OBJECTIVE
---------
Build two independent FastAPI applications that store data in CSV files (not in a database or JSON file). Practice CSV reading/writing, REST methods, path and query parameters, Pydantic validation, HTTP status codes, business rules, and persistence after server restart.

You must implement both activities. Each activity must have its own CSV file and different business logic.

IMPORTANT
---------
- Store records only in the specified CSV files.
- Use JSON for API request and response bodies; use CSV for permanent storage.
- Use Python's built-in csv module (DictReader and DictWriter).
- Do not use a database, pandas, or an in-memory list as the only data store.
- Use unique IDs. IDs must not be reused after deleting a record during normal operation.
- Preserve CSV headers even when all rows are deleted.
- After every successful POST, PUT, PATCH, or DELETE, the updated data must be saved in the CSV file.
- Use Pydantic models for request validation and meaningful HTTPException responses.
- Provide Swagger documentation through FastAPI's /docs page.


ACTIVITY 1: COURSE ENROLLMENT MANAGEMENT
========================================

Scenario:
A training institute wants to manage course enrollments. Learners can register for a course, update their details, change their course or status, and cancel enrollment. A learner's email must be unique across active records.

CSV file: enrollments.csv

CSV header (exact order):
enrollment_id,student_name,email,course,fee_paid,status

Sample data:
101,Arun,arun@example.com,Python,12000,Active
102,Meena,meena@example.com,Playwright,15000,Active
103,Ravi,ravi@example.com,FastAPI,10000,Completed

Allowed courses and total course fees:
- Python: 12000
- Playwright: 15000
- FastAPI: 10000

Allowed status values: Active, Completed, Cancelled

Business rules:
1. student_name cannot be empty.
2. email must have a valid email format and must be unique (case-insensitive) among all existing enrollment rows.
3. course must be one of the three allowed courses.
4. fee_paid must be a non-negative integer and must not exceed the selected course's total fee.
5. New enrollments always start with status = Active.
6. An enrollment can be marked Completed only when fee_paid equals the full course fee.
7. A Cancelled enrollment cannot be changed back to Active or Completed.
8. Deleting an enrollment removes its row permanently from the CSV file.

Required endpoints:

1. GET /enrollments
   Return all enrollments.
   Optional query parameters:
   - course: filter by course name
   - status: filter by enrollment status
   - search: partial match on student_name, case-insensitive
   Multiple filters must work together (AND logic).
   Example: GET /enrollments?course=FastAPI&status=Active

2. GET /enrollments/{enrollment_id}
   Return one enrollment by ID.
   Return 404 if not found.

3. POST /enrollments
   Create a new enrollment and save it to enrollments.csv.
   Generate a unique enrollment_id on the server.
   Input example:
   {"student_name":"Divya","email":"divya@example.com","course":"FastAPI","fee_paid":5000}
   Return 201 Created with the complete new record.
   Return 409 Conflict for a duplicate email.

4. PUT /enrollments/{enrollment_id}
   Replace all editable fields of an existing enrollment.
   Require student_name, email, course, fee_paid, and status in the body.
   Preserve enrollment_id. Apply all validation and business rules.
   Example:
   {"student_name":"Divya R","email":"divya@example.com","course":"FastAPI","fee_paid":10000,"status":"Completed"}
   Return 200 OK; 404 if the ID does not exist.

5. PATCH /enrollments/{enrollment_id}
   Update only the fields provided. Unspecified fields must remain unchanged.
   Example: {"fee_paid":10000,"status":"Completed"}
   A patch that changes course must validate the existing or newly supplied fee_paid against the NEW course fee.
   Return 200 OK, or 404 if not found.

6. DELETE /enrollments/{enrollment_id}
   Permanently delete the row from enrollments.csv.
   Return 204 No Content, or 404 if not found.

Activity 1 logic to demonstrate:
- Duplicate prevention
- Multiple query filters
- Fee validation based on chosen course
- Status transition rule
- PUT (complete replacement) versus PATCH (partial modification)


ACTIVITY 2: INVENTORY AND STOCK MANAGEMENT
==========================================

Scenario:
A small electronics store maintains products and stock levels. Products may be added, edited, restocked, sold, or removed. Stock must never become negative, and a product cannot be sold when there is insufficient stock.

CSV file: inventory.csv

CSV header (exact order):
product_id,product_name,category,unit_price,quantity,reorder_level

Sample data:
201,Keyboard,Accessories,800,15,5
202,Mouse,Accessories,450,4,5
203,Monitor,Displays,9500,8,2

Business rules:
1. product_name and category cannot be empty.
2. product_name must be unique (case-insensitive) across inventory rows.
3. unit_price must be greater than 0 (allow up to two decimal places).
4. quantity must be a non-negative integer.
5. reorder_level must be a non-negative integer.
6. A product is low stock when quantity <= reorder_level.
7. A sale must request a positive integer quantity and may proceed only when sufficient stock exists.
8. A restock must add a positive integer quantity; it must not replace the existing quantity.
9. DELETE is allowed only when the product's quantity equals 0. Otherwise return 409 Conflict.

Required endpoints:

1. GET /products
   Return all products.
   Optional query parameters:
   - category: exact category match, case-insensitive
   - low_stock: true or false
   Example: GET /products?low_stock=true
   If low_stock=false, return only products that are NOT low stock.

2. GET /products/{product_id}
   Return the requested product; 404 if missing.

3. POST /products
   Add a product and write it to inventory.csv.
   Generate a unique product_id on the server.
   Input example:
   {"product_name":"Webcam","category":"Accessories","unit_price":2200,"quantity":10,"reorder_level":3}
   Return 201 Created. Return 409 for duplicate product_name.

4. PUT /products/{product_id}
   Replace all editable product fields: product_name, category, unit_price, quantity, reorder_level.
   Preserve product_id. All fields are mandatory.
   Return 200 OK, or 404 if missing.

5. PATCH /products/{product_id}
   Update only the supplied fields.
   Example: {"unit_price":2400,"reorder_level":4}
   Do not overwrite fields that were not supplied.
   Return 200 OK, or 404 if missing.

6. DELETE /products/{product_id}
   Remove a product from the CSV only when quantity = 0.
   Return 204 No Content on success; 409 if stock remains; 404 if not found.

7. POST /products/{product_id}/sell
   Input: {"quantity":3}
   Subtract the sold quantity from available stock and persist the new quantity.
   If requested quantity exceeds available stock, return 409 Conflict and do not modify the CSV.
   Return 200 OK with product_id, sold_quantity, remaining_quantity, and total_amount (quantity sold x unit_price).

8. POST /products/{product_id}/restock
   Input: {"quantity":10}
   Add the quantity to current stock and save the result.
   Return 200 OK with product_id, added_quantity, and new_quantity.

Activity 2 logic to demonstrate:
- Stock calculations
- Low-stock filtering
- Sale rejection when quantity is insufficient
- Incrementing stock through restock
- Conditional deletion
- PUT versus PATCH


CSV FILE HANDLING REQUIREMENTS (BOTH ACTIVITIES)
================================================

1. On startup, if the required CSV does not exist, create it with the correct header.
2. Read the CSV with csv.DictReader. All values from CSV are strings; convert them to the correct Python types for calculations and API responses.
3. Write records with csv.DictWriter using the exact header order.
4. Never append an extra header row when inserting new data.
5. When modifying or deleting a row, rewrite the CSV so that the stored result matches the API response.
6. Prefer writing a temporary CSV and replacing the original file after a successful write, to reduce the chance of a partially written file.
7. Never save a change when validation fails.
8. Ensure IDs are unique and do not collide with IDs already used. A simple option is to keep a separate durable counter; alternatively use UUID-style IDs. If using the sample numeric IDs, account for deletion and restart.
9. Document one limitation of CSV storage, such as concurrent writes by multiple API requests, and explain how you would address it in a production application.


MINIMUM TEST SCENARIOS
======================

Run and show evidence for at least these cases:

Course enrollments:
[ ] List all enrollments.
[ ] Filter active FastAPI enrollments.
[ ] Create a valid enrollment.
[ ] Reject a duplicate email.
[ ] Reject fee_paid greater than course fee.
[ ] Reject Completed status when full fee is not paid.
[ ] PUT updates all editable fields.
[ ] PATCH updates only fee_paid, leaving other fields unchanged.
[ ] Reject reactivating a Cancelled enrollment.
[ ] DELETE an enrollment and confirm it no longer exists.

Inventory:
[ ] List all products.
[ ] Filter low-stock products.
[ ] Create a valid product.
[ ] Reject duplicate product_name.
[ ] Reject a product with negative quantity.
[ ] Sell 3 units and verify reduced stock.
[ ] Reject a sale above available stock and verify no change.
[ ] Restock 10 units and verify increased stock.
[ ] PUT replaces product details; PATCH changes only price.
[ ] Reject deletion when quantity > 0.
[ ] Allow deletion when quantity = 0.

For both applications:
[ ] Restart the server and confirm the CSV changes are still present.
[ ] Verify that an unknown ID returns 404.
[ ] Verify invalid request bodies return a suitable 4xx response (normally FastAPI 422).
[ ] Demonstrate the endpoints using /docs or curl/Postman.


SUBMISSION REQUIREMENTS
=======================

Submit one GitHub repository containing:
- activity_1/main.py
- activity_1/enrollments.csv
- activity_2/main.py
- activity_2/inventory.csv
- requirements.txt
- README.md with environment setup, run commands, endpoint summary and CSV design decisions
- Screenshots or a short recording showing successful and failed API requests

Recommended commands (run each activity from its own directory):
  pip install -r ../requirements.txt
  uvicorn main:app --reload

Default API documentation URL: http://127.0.0.1:8000/docs
Run one activity at a time on port 8000, or use a different port for the second activity.


EVALUATION (100 MARKS)
======================
- Correct REST endpoints and HTTP methods: 25
- Business rules and validation: 25
- CSV reading, writing, persistence and ID handling: 25
- Error handling and test coverage: 15
- Project structure, documentation and demonstration: 10

BONUS (OPTIONAL)
================
- Implement pagination for GET list endpoints.
- Add automated tests using pytest and FastAPI TestClient.
- Handle simultaneous CSV writes safely and explain your approach.

FINAL EXPECTATION
=================
Build working APIs, not just endpoint definitions. An API request must change the correct CSV row, enforce the stated business rules, return the expected status code, and still work after restarting the server.
