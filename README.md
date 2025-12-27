
# Vikmo – Sales Order & Inventory Lite

A backend API for managing sales orders and inventory in a B2B auto parts
distribution workflow, built using Django REST Framework.


## Project Overview

This project is a Sales Order & Inventory Management System built using Django REST Framework as part of the Vikmo Fresher Developer Assignment.

It simulates a simplified B2B workflow for auto parts distribution, where:

- Admin manages products, inventory, and dealers
- Dealers place sales orders
- The system automatically validates stock and manages inventory
- Orders follow a strict lifecycle with enforced business rules

The application is API-only and fully testable using Postman or Curl.


## Features Implemented

#### 1. Product Management

- Create, read, update, and delete products

- Unique SKU enforced at database level

- Inventory record auto-created for every product

- Deletion restricted if product is linked to orders

#### 2. Inventory Management

- One-to-one relationship with Product

- Manual stock adjustments allowed (admin only)

- Stock cannot be negative

- Inventory changes are audit-logged

- Stock automatically updated on order confirmation

#### 3. Dealer Management

- CRUD operations for dealers

- Dealers can place multiple orders

- Deletion restricted if dealer has existing orders

#### 4. Order Management

- Draft → Confirmed → Delivered status flow

- Auto-generated order number (ORD-YYYYMMDD-XXXX)

- Orders contain multiple line items

- Unit price preserved at order time

- line_total and total_amount auto-calculated

- Confirmed orders deduct inventory

- Deleting confirmed orders restores stock

#### 5. Business Rules Enforcement

- Stock validation before confirmation

- Atomic transactions to prevent race conditions

- Confirmed and delivered orders cannot be edited

- Delivered orders cannot be deleted

- Clear and meaningful error messages

#### 6. Reporting & Testing 

- Order summary/report endpoint

- Unit tests for critical business flows

- APIs tested using Postman

## Tech Stack

- Backend: Python 3.10+, Django 4.2

- API Framework: Django REST Framework

- Database: SQLite

- Testing: DRF APITestCase

- API Testing: Postman


## Setup Instructions

- Clone the Repository
```bash
git clone https://github.com/neenukrishna/VIKMO
cd vikmo
```

- Create & Activate Virtual Environment
```bash
python -m venv venv
source venv/bin/activate   # Linux / Mac
venv\Scripts\activate      # Windows
```
- Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```
- Apply Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```
- Run Development Server
```bash
python manage.py runserver
```

## API Documentation

### Products

| Method | Endpoint | Description |
|------|---------|------------|
| GET | `/api/products/` | List all products with stock |
| POST | `/api/products/` | Create a new product |
| GET | `/api/products/{id}/` | Get product details |
| PUT | `/api/products/{id}/` | Update product |
| DELETE | `/api/products/{id}/` | Delete product (protected) |

### Dealers

| Method | Endpoint | Description |
|------|---------|------------|
| GET | `/api/dealers/` | List all dealers |
| POST | `/api/dealers/` | Create a dealer |
| GET | `/api/dealers/{id}/` | Dealer details |
| PUT | `/api/dealers/{id}/` | Update dealer |
| DELETE | `/api/dealers/{id}/` | Delete dealer (protected) |

### Orders

| Method | Endpoint | Description |
|------|---------|------------|
| GET | `/api/orders/` | List all orders |
| POST | `/api/orders/` | Create draft order |
| GET | `/api/orders/{id}/` | Get order with items |
| PUT | `/api/orders/{id}/` | Update draft order |
| POST | `/api/orders/{id}/confirm/` | Confirm order |
| POST | `/api/orders/{id}/deliver/` | Mark order delivered |
| GET | `/api/orders/summary/` | Orders summary report |

### Inventory (Admin Only)

| Method | Endpoint | Description |
|------|---------|------------|
| GET | `/api/inventory/` | List inventory |
| PUT | `/api/inventory/{id}/` | Manual stock update |


## Example Requests/Responses

#### All APIs are RESTful and accept/return JSON.
Base URL: `http://127.0.0.1:8000/api/`

### 1. Create Product

**POST** `/products/`

Request:
```json
{
  "name": "Brake Pad",
  "sku": "BP001",
  "price": 500
}
```

Response:
```json
{
  "id": 1,
  "name": "Brake Pad",
  "sku": "BP001",
  "price": "500.00",
  "inventory": {
    "id": 1,
    "quantity": 0
  }
}
```

### 2. Update Inventory (Admin)

**PUT** `/inventory/1/`

```json
{
  "quantity": 100
}
```

Response:
```json
{
  "id": 1,
  "product": 1,
  "product_name": "Brake Pad",
  "sku": "BP001",
  "quantity": 100
}
```

### 3. Create Dealer

**POST** `/dealers/`

Request:
```json 
{
  "name": "ABC Motors",
  "email": "abc@example.com",
  "phone": "8596478545"
}
```
Response:

```json
{
  "id": 1,
  "name": "ABC Motors",
  "email": "abc@example.com",
  "phone": "8596478545"
}
```

### 4. Create Draft Order

**POST** `/orders/`

Request:
```json
{
  "dealer": 1,
  "items": [
    {
      "product": 1,
      "quantity": 10
    }
  ]
}
```

Response:

```json
{
  "id": 1,
  "order_number": "ORD-20251227-0001",
  "dealer": 1,
  "status": "DRAFT",
  "total_amount": "5000.00",
  "items": [
    {
      "product": 1,
      "quantity": 10,
      "unit_price": "500.00",
      "line_total": "5000.00"
    }
  ]
}
```

### 5. Confirm Order

**POST** `/orders/1/confirm/`

Response:

```json
{
  "message": "Order confirmed successfully"
}
```

### 6. Deliver Order

**POST** `/orders/1/deliver/`

Response:

```json
{
  "message": "Order marked as delivered"
}
```
## Unit Tests

#### Unit tests validate:
- Draft order creation

- Stock validation on confirmation

- Order delivery

- Editing restrictions

#### Run tests using:

```bash
python manage.py test
```

## Assumptions Made

- Authentication and user roles are not implemented; inventory APIs are treated as admin-only.
- Dealers are created and managed by the admin.
- Product price is saved at the time of ordering and does not change later.
- Stock is reduced only when an order is confirmed.
- Delivered orders are final and cannot be changed.
- SQLite is used for simplicity.