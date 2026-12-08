# Inventory API — Learning Notes

## 1. Project Goal & Strategy
- **What we're building:** The backend API for an online store's inventory system (no frontend UI).
  - Manage products (create, list, find by ID, update, delete)
  - Manage stock (restock, sell, reject insufficient stock)
  - Track inventory (available stock, low stock alerts, stock movement history)
  - Manage users and roles later (Admin, Employee, Customer)
- **Step-by-step approach:** Build and test all core logic **in Python memory first**, then add a database (PostgreSQL), authentication, concurrency/transactions, caching (Redis), and deployment (Docker) one layer at a time.

---

## 2. Virtual Environments (`venv`)
- **Why use a `venv`:** Isolates this project's packages from global Python and other projects so versions don't conflict.
- **Watch out for multiple environments:** Having another environment in a parent folder (like `..\.venv`) alongside the project's `venv` can cause the terminal or editor to use the wrong one.
- **How to verify:** Run `pip --version` to see the exact folder path `pip` points to—confirm it points inside `inventory-api\venv` before installing packages.

---

## 3. Dependency Management (`requirements.txt`)
- **Purpose:** A plain-text list of external packages the project needs, so the same environment can be recreated anywhere.
- **Format rules:**
  - List **one package name per line** (e.g., `fastapi`, `uvicorn`).
  - Optional extras go in square brackets (e.g., `uvicorn[standard]`).
  - Optional version constraints go after the name (`==` for exact version, `>=` for minimum version).
  - Blank lines are ignored; lines starting with `#` are comments.
- **Installed so far:** `fastapi` and `uvicorn` (which automatically installed `pydantic` and `starlette` as dependencies inside `inventory-api\venv`).

---

## 4. Terminal Flag Logic (`-m` vs `-r`)
A flag always belongs to the program immediately before it:

- **`-m` (module) belongs to `python`:**
  - Tells `python` to run an installed module by name instead of looking for a `.py` file.
  - Example pattern: `python -m pip ...` (guarantees `pip` runs from that specific `python`).
  - **Never** pass `-m` directly to `pip install`.
- **`-r` (requirement file) belongs to `pip install`:**
  - Tells `pip install` to read package names from a file instead of treating the filename as a package name on PyPI.
  - Direct `pip` pattern: `pip install -r requirements.txt`
  - Via `python` pattern: `python -m pip install -r requirements.txt`

---

## 5. Pydantic Models (`BaseModel` & `Field`)
- **Role:** Acts as a strict input validator/gatekeeper—FastAPI checks incoming JSON against the model before running the route function (returning `422` automatically on bad input).
- **Validation constraints (`Field`):**
  - `gt=0` (*greater than 0*) — enforces positive values like `price`.
  - `ge=0` (*greater than or equal to 0*) — enforces non-negative values like `quantity`.
- **Why separate Create vs Update models:**
  - **Create (`ProductCreate`):** All fields required (`name`, `price`, `quantity`).
  - **Update (`ProductUpdate`):** Uses `Optional[...] = None` so omitted fields don't overwrite existing data, while still validating constraints (like `gt=0`) *if* a value is sent. Keeps `quantity` out so stock only changes via stock actions.
- **Converting to plain dictionary:** `.model_dump()` turns a validated Pydantic object into a normal Python `dict` for storing in `products`.

---

## 6. REST HTTP Verbs (`GET`, `POST`, `PATCH`, `DELETE`)
The URL names the **resource** (`/products`, `/products/{product_id}`), and the HTTP verb names the **action**:

- **`GET` (Read):** Fetches data without modifying anything; no JSON request body (e.g., `/`, `/products`, `/products/{product_id}`).
- **`POST` (Create / Action):** Sends a JSON body to create a new record (`/products`) or trigger an action (`/add`, `/sell`).
- **`PATCH` (Partial Update):** Modifies *only* the fields provided (`is not None`) rather than replacing the whole item (which is `PUT`). Always check each optional field with independent `if` statements (not `elif`) so multiple fields can update at once.
- **`DELETE` (Remove):** Deletes a targeted item by ID (`/products/{product_id}`).
- **Why routes don't collide on `/products/{product_id}`:** FastAPI matches `(HTTP Method + URL)` together, so `GET`, `PATCH`, and `DELETE` can share the same path cleanly.

---

## 7. Core Python & FastAPI Patterns Used
- **Dictionary keyed by ID (`products`):** Maps `int` IDs (`1`, `2`, ...) to product data for fast lookup, existence checks (`in`), updates, and deletion (`del`).
- **`global next_id`:** Required inside a function whenever reassigning a module-level integer (`next_id += 1`); `products` doesn't need `global` because only its inner keys are modified.
- **Typed path parameter (`product_id: int`):** Converts URL text `"1"` into integer `1` to match dictionary keys (and rejects non-integers like `/products/abc`).
- **`HTTPException(status_code=404, ...)`:** Returns a clean `404 Not Found` error instead of crashing with a `KeyError` when an ID doesn't exist.

---

## 8. Stock Management & Business Rules (Stage 3)
- **Dedicated `StockChange` model (`Field(gt=0)`):** Enforces a JSON request body (`{"quantity": ...}`) and blocks `0` or negative values (preventing a plain `int` parameter from becoming a query param or allowing negative sales to add stock).
- **Saving `prev_quantity` first:** Captures the quantity *before* adding or subtracting so both responses and history logs accurately record the before/after state.
- **`404` vs `400` errors:**
  - `404 Not Found` → the product ID doesn't exist.
  - `400 Bad Request` → the request format is valid, but violates a business rule (e.g., selling more than available stock).
- **Log only on success:** Append to `stock_history` only after validation passes—never inside a rejected `400` branch.

---

## 9. Inventory Tracking & Python Fundamentals (Stage 4)
- **Full `list` of dicts vs bounded queue (`deque(maxlen=4)`):** Storing all movement dicts in a `list` keeps lifetime totals and per-product history accurate, while slicing `[-limit:]` still gives the last N orders.
- **`dict` loop vs `list` loop:**
  - `for key in my_dict:` iterates over **keys** (`my_dict[key]`).
  - `for item in my_list:` iterates over **items directly** (no `my_list[item]`), OR use `range(len(my_list))` when looping by index `0..n-1`.
- **Common Python pitfalls learned:**
  - Use built-in **`len(my_list)`**, not `.len()`.
  - Use **`range(...)`** for index ranges, not `my_list(...)` (`()` tries to call the list as a function).
  - **Variable shadowing:** Never give a function the same name as a global list/dict (e.g., `def stock_history` overwrites the `stock_history` list!).
  - **Copied loop variables:** Watch out for stale global loop variables (like `i`) hiding a typo inside another function.
  - **`datetime.now()` vs `datetime.time()`:** `datetime.now()` reads the current date & time; `datetime.time()` creates `00:00:00`.
- **Query parameters:** Function parameters with defaults that aren't in `{...}` in the route path (like `threshold: int = 10` or `limit: int = 4`) automatically become URL query parameters (`?threshold=5`).

---

## 10. Modular Architecture & Packages (Stage 5)
- **Separation of concerns:** Split the single file by responsibility:
  - `app/schemas.py` → Pydantic input shapes (`ProductCreate`, `ProductUpdate`, `StockChange`)
  - `app/storage.py` → in-memory state (`products`, `stock_history`, `next_id`, `next_index()`)
  - `app/routers/products.py` → Product CRUD routes
  - `app/routers/inventory.py` → Stock actions (`/add`, `/sell`) & inventory tracking routes
  - `main.py` → thin root entry point (`FastAPI()`, `GET /`, and `app.include_router(...)`)
- **Modules vs Packages (`__init__.py`):**
  - A `.py` file is a **module**; a folder containing an empty `__init__.py` becomes an importable **package** (`app/`, `app/routers/`).
  - Because Uvicorn starts from `inventory-api/`, every file—even inside `app/routers/`—imports from the project root (`from app.schemas import ...`, `from app.storage import ...`).
- **Sharing state across files (`next_index()`):**
  - `global next_id` only updates the variable inside its own file; importing an `int` into another file copies its value. Keeping `next_index()` inside `app/storage.py` updates `next_id` reliably from any router.
  - `products` and `stock_history` stay shared across modules because Python caches imported modules and routes mutate them in place (`products[...] = ...`, `.append(...)`).
- **`APIRouter` & avoiding circular imports:**
  - Routers register endpoints on `router = APIRouter()` instead of importing `app` from `main.py` (avoiding A ↔ B circular imports).
  - `main.py` wires them in with `app.include_router(...)`, keeping import flow strictly one-way (`schemas` & `storage` → `routers` → `main.py`).
  - `tags=[...]` organizes `/docs` into sections without changing URLs; `prefix="..."` prepends a base URL path when every route in that router shares it.

---

## 11. Git & GitHub Workflow
- **The 4 zones:** `Working Folder` (disk) → `Staging Area` (packing box) → `Local Repo (.git)` (saved snapshots on PC) → `Remote (GitHub)` (online copy).
- **`.gitignore`:** Filter list telling Git what to skip.
  - **Ignore:** `venv/`, `__pycache__/`, `*.pyc`, `.env` (secrets/passwords).
  - **Keep tracked:** `requirements.txt` (needed to rebuild `venv/` anywhere).
- **One-time repo setup:**
  - `git init` — creates `.git/` and starts tracking the folder.
  - `git branch -M main` — renames the default branch to `main`.
  - `git remote add origin <URL>` — saves `origin` as a short nickname for the GitHub repo URL.
  - `git push -u origin main` — pushes `main` and permanently links local `main` to `origin/main` (`-u`).
- **Daily Git loop:**
  1. `git status` — inspect modified/untracked files before staging.
  2. `git add .` — move all non-ignored changes into the Staging Area.
  3. `git commit -m "..."` — save a numbered snapshot in local `.git` with a message (`-m`).
  4. `git push` — upload committed snapshots to GitHub (no `-u origin main` needed after the first push).

---

## 12. Current Status & Next Step
- **Done:** Setup (`venv`, `requirements.txt`), Stages 1–4 (Products CRUD, Add/Sell stock, Inventory tracking), Stage 5 (Modular `app/` package & `APIRouter` architecture), Stage 5 pushed to GitHub (`suraj-codes-24/inventory`).
- **Next:** Fix `.gitignore` to track `requirements.txt` (and ignore `.env`) + push update, then start **Stage 6 — PostgreSQL** (DB choice + `sqlalchemy` / `psycopg2-binary` + `database.py` & `models.py`).
