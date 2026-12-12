import csv
import os
from decimal import Decimal
from fastapi import FastAPI, HTTPException

app = FastAPI()

CSV_FILE = "inventory.csv"
HEADERS = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]

def read_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(HEADERS)
        return []

    items = []
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            qty = int(row["quantity"])
            reorder = int(row["reorder_level"])
            price = float(row["unit_price"])

            items.append({
                "product_id": int(row["product_id"]),
                "product_name": row["product_name"],
                "category": row["category"],
                "unit_price": int(price) if price.is_integer() else price,
                "quantity": qty,
                "reorder_level": reorder,
                "low_stock": qty <= reorder,  # Rule 6
            })
    return items

def write_csv(items):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        for item in items:
            writer.writerow({k: item[k] for k in HEADERS})

def validate_product(data):
    required = ["product_name", "category", "unit_price", "quantity", "reorder_level"]
    for field in required:
        if field not in data:
            raise HTTPException(400, f"Missing required field: {field}")

    # product_name and category cannot be empty
    name = str(data["product_name"]).strip()
    category = str(data["category"]).strip()
    if not name or not category:
        raise HTTPException(400, "product_name and category cannot be empty.")

    # unit_price > 0 and max 2 decimal places
    price = data["unit_price"]
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        raise HTTPException(400, "unit_price must be greater than 0.")
    if Decimal(str(price)).as_tuple().exponent < -2:
        raise HTTPException(400, "unit_price allows up to two decimal places.")

    # quantity and reorder_level must be non-negative integers
    qty = data["quantity"]
    reorder = data["reorder_level"]
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
        raise HTTPException(400, "quantity must be a non-negative integer.")
    if isinstance(reorder, bool) or not isinstance(reorder, int) or reorder < 0:
        raise HTTPException(400, "reorder_level must be a non-negative integer.")

    return {
        "product_name": name,
        "category": category,
        "unit_price": int(price) if float(price).is_integer() else round(float(price), 2),
        "quantity": qty,
        "reorder_level": reorder,
        "low_stock": qty <= reorder,
    }


def validate_positive_qty(data):
    qty = data.get("quantity")
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        raise HTTPException(400, "quantity must be a positive integer.")
    return qty

# --- Endpoints ---
'''
1. GET /products
   Return all products.
   Optional query parameters:
   - category: exact category match, case-insensitive
   - low_stock: true or false
   Example: GET /products?low_stock=true
   If low_stock=false, return only products that are NOT low stock.
'''
@app.get("/products")
def get_products(category: str = None, low_stock: bool = None):
    items = read_csv()

    if category is not None:
        items = [i for i in items if i["category"].lower() == category.strip().lower()]

    if low_stock is not None:
        items = [i for i in items if i["low_stock"] == low_stock]

    return items

'''
2. GET /products/{product_id}
   Return the requested product; 404 if missing.
'''
@app.get("/products/{product_id}")
def get_product(product_id: int):
    for item in read_csv():
        if item["product_id"] == product_id:
            return item
    raise HTTPException(404, "Product not found.")

'''
3. POST /products
   Add a product and write it to inventory.csv.
   Generate a unique product_id on the server.
   Input example:
   {"product_name":"Webcam","category":"Accessories","unit_price":2200,"quantity":10,"reorder_level":3}
   Return 201 Created. Return 409 for duplicate product_name.
'''
@app.post("/products", status_code=201)
def create_product(data: dict):
    clean = validate_product(data)
    items = read_csv()

    # Unique product_name (case-insensitive)
    if any(i["product_name"].lower() == clean["product_name"].lower() for i in items):
        raise HTTPException(409, "Product name already exists.")

    next_id = max((i["product_id"] for i in items), default=200) + 1
    new_item = {"product_id": next_id, **clean}

    items.append(new_item)
    write_csv(items)
    return new_item

'''
4. PUT /products/{product_id}
   Replace all editable product fields: product_name, category, unit_price, quantity, reorder_level.
   Preserve product_id. All fields are mandatory.
   Return 200 OK, or 404 if missing.
'''
@app.put("/products/{product_id}")
def update_product(product_id: int, data: dict):
    clean = validate_product(data)
    items = read_csv()

    for idx, item in enumerate(items):
        if item["product_id"] == product_id:
            # Check duplicate name against other products
            if any(
                i["product_id"] != product_id
                and i["product_name"].lower() == clean["product_name"].lower()
                for i in items
            ):
                raise HTTPException(409, "Product name already exists.")

            updated = {"product_id": product_id, **clean}
            items[idx] = updated
            write_csv(items)
            return updated

    raise HTTPException(404, "Product not found.")

'''
5. PATCH /products/{product_id}
   Update only the supplied fields.
   Example: {"unit_price":2400,"reorder_level":4}
   Do not overwrite fields that were not supplied.
   Return 200 OK, or 404 if missing.
'''
@app.patch("/products/{product_id}")
def patch_product(product_id: int, data: dict):
    items = read_csv()

    for idx, item in enumerate(items):
        if item["product_id"] == product_id:
            # Validate only the fields provided
            clean = {}
            if "product_name" in data:
                name = str(data["product_name"]).strip()
                if not name:
                    raise HTTPException(400, "product_name cannot be empty.")
                if any(
                    i["product_id"] != product_id
                    and i["product_name"].lower() == name.lower()
                    for i in items
                ):
                    raise HTTPException(409, "Product name already exists.")
                clean["product_name"] = name

            if "category" in data:
                category = str(data["category"]).strip()
                if not category:
                    raise HTTPException(400, "category cannot be empty.")
                clean["category"] = category

            if "unit_price" in data:
                price = data["unit_price"]
                if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
                    raise HTTPException(400, "unit_price must be greater than 0.")
                if Decimal(str(price)).as_tuple().exponent < -2:
                    raise HTTPException(400, "unit_price allows up to two decimal places.")
                clean["unit_price"] = int(price) if float(price).is_integer() else round(float(price), 2)

            if "quantity" in data:
                qty = data["quantity"]
                if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                    raise HTTPException(400, "quantity must be a non-negative integer.")
                clean["quantity"] = qty

            if "reorder_level" in data:
                reorder = data["reorder_level"]
                if isinstance(reorder, bool) or not isinstance(reorder, int) or reorder < 0:
                    raise HTTPException(400, "reorder_level must be a non-negative integer.")
                clean["reorder_level"] = reorder

            # Update the item with cleaned fields
            item.update(clean)
            # Recalculate low_stock
            item["low_stock"] = item["quantity"] <= item["reorder_level"]
            items[idx] = item
            write_csv(items)
            return item

    raise HTTPException(404, "Product not found.")

'''
6. DELETE /products/{product_id}
   Remove a product from the CSV only when quantity = 0.
   Return 204 No Content on success; 409 if stock remains; 404 if not found.
'''
@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    items = read_csv()

    for item in items:
        if item["product_id"] == product_id:
            # Only allow DELETE when quantity == 0
            if item["quantity"] != 0:
                raise HTTPException(409, "Cannot delete product unless quantity is 0.")

            items = [i for i in items if i["product_id"] != product_id]
            write_csv(items)
            return

    raise HTTPException(404, "Product not found.")

'''
7. POST /products/{product_id}/sell
   Input: {"quantity":3}
   Subtract the sold quantity from available stock and persist the new quantity.
   If requested quantity exceeds available stock, return 409 Conflict and do not modify the CSV.
   Return 200 OK with product_id, sold_quantity, remaining_quantity, and total_amount (quantity sold x unit_price).
'''
@app.post("/products/{product_id}/sell")
def sell_product(product_id: int, data: dict):
    sell_qty = validate_positive_qty(data)
    items = read_csv()

    for item in items:
        if item["product_id"] == product_id:
            # Proceed only when sufficient stock exists
            if sell_qty > item["quantity"]:
                raise HTTPException(409, "Insufficient stock.")

            item["quantity"] -= sell_qty
            item["low_stock"] = item["quantity"] <= item["reorder_level"]
            write_csv(items)
            return item

    raise HTTPException(404, "Product not found.")

'''
8. POST /products/{product_id}/restock
   Input: {"quantity":10}
   Add the quantity to current stock and save the result.
   Return 200 OK with product_id, added_quantity, and new_quantity.
'''
@app.post("/products/{product_id}/restock")
def restock_product(product_id: int, data: dict):
    add_qty = validate_positive_qty(data)
    items = read_csv()

    for item in items:
        if item["product_id"] == product_id:
            item["quantity"] += add_qty
            item["low_stock"] = item["quantity"] <= item["reorder_level"]
            write_csv(items)
            return item

    raise HTTPException(404, "Product not found.")