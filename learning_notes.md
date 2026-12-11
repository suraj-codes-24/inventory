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
- **Q&A & lessons learned while practicing Git:**
  - *Staging only specific files:* list filenames separated by spaces (`git add file1 file2`) instead of `.` (unstaged edits stay safe locally; `git restore --staged <file>` unstages without deleting edits).
  - *`git push main` vs `git push`:* `git push` expects `<remote> <branch>` (`git push origin main`), so passing one word makes Git treat `"main"` as the remote name.
  - *Folder scope trap:* running `git add .` from inside a subfolder (like `app/`) skips modified files in parent folders (`../main.py`, `../requirements.txt`)—always run `git status` and `git add .` from the repo root (`inventory-api/`).
  - *Deleting tracked files:* `Remove-Item <file>` deletes on disk (`git add .` stages the deletion); `git rm <file>` deletes and stages in one step.

---

## 12. PostgreSQL & SQLAlchemy (Stage 6)
- **Why PostgreSQL + Local Docker choice:**
  - Replaces temporary in-memory dicts/lists (`app/storage.py`) with persistent tables on disk.
  - Running `postgres:17` in local Docker (`-p 5432:5432`, `-v inventory_pgdata:/var/lib/postgresql/data`) keeps FastAPI running normally in `(venv)` offline without Windows installer clutter (pinning `:17` preserves `/var/lib/postgresql/data`, which changed in Postgres 18+). App deployment stays Stage 8!
  - `psql` essentials: `\dt` lists tables, `\d <table>` inspects columns/keys, `\q` exits, and SQL statements require a trailing `;` (without `;`, `psql` waits with `inventory_db-#`).
- **Python DB stack & `.env`:**
  - `sqlalchemy` (ORM), `psycopg[binary]` (Psycopg v3 driver for Python 3.13 using `postgresql+psycopg://`), and `python-dotenv` (`load_dotenv()` + `os.getenv("DATABASE_URL")` so credentials stay in `.env`, out of GitHub).
- **Connection layer (`app/database.py`):**
  - `engine` (connection pool), `SessionLocal` (`autocommit=False` so transactions save only on explicit `db.commit()`), `Base(DeclarativeBase)`.
  - **Q: What is the logic behind `get_db()`?**
    - Each API request needs its own isolated DB session (not one shared global session that would mix concurrent transactions or leak connections on errors).
    - `get_db()` opens `db = SessionLocal()`, uses `try: yield db` to lend the session and pause while the route executes, and `finally: db.close()` guarantees cleanup even if the route raises `404`/`400`.
    - Must sit in the route's **parameters** (`db: Session = Depends(get_db)`), never inside the function body (otherwise FastAPI never calls `get_db()`).
- **Tables & Foreign Keys (`app/models.py` vs `app/schemas.py`):**
  - `schemas.py` (Pydantic) = API JSON validation; `models.py` (SQLAlchemy) = real SQL tables (`Product`, `StockHistory`).
  - `ForeignKey("products.id", ondelete="SET NULL")` + `nullable=True`: deleting a product sets `product_id` to `NULL` on old history rows instead of crashing or losing sales totals in `/inventory/summary`.
  - `default=datetime.now` (no `()`) evaluates fresh per row instead of freezing at server startup time.
  - **DB bug caught in `psql`:** `Base.metadata.create_all(bind=engine)` only creates missing tables—it **never** renames/alters columns on existing tables! When old column names (`Product_id`, `new_changed`) were created on an early boot, we ran `DROP TABLE stock_history;` in `psql` and restarted Uvicorn so `create_all()` rebuilt it cleanly.
- **SQLAlchemy Queries, `flush`, `refresh` & Q&A:**
  - `Product(**product.model_dump())` unpacks dict keys into keyword args; `db.flush()` runs `INSERT` inside the transaction so Postgres generates `new_product.id` before adding `StockHistory`, and one `db.commit()` saves both permanently.
  - **Q: When `db.commit()` runs, is the object destroyed or `None`, and why `db.refresh()`?**
    - Neither—because `expire_on_commit=True`, `db.commit()` clears cached attributes ("expired") so Python won't trust stale data. Reading attributes while `db` is open triggers a silent `SELECT`; calling `db.refresh(...)` reloads all DB columns (including generated `id`/timestamps) upfront before returning an ORM object (preventing `DetachedInstanceError` after `db.close()`). Optional if returning a plain dict of values saved before `commit()`.
  - **Q: How to fetch the last N history entries without Python `[-limit:]` slicing?**
    - Chain `.order_by(StockHistory.id.desc()).limit(limit).all()` so Postgres sorts descending and returns only `limit` rows directly.
  - **SQL aggregation & empty tables:** `func` is imported from `sqlalchemy` (not `sqlalchemy.orm`), and `func.sum(...).scalar() or 0` is needed because SQL `SUM()` returns `NULL` (`None`) when 0 rows match.

---

## 13. Users, Auth Concepts & Setup (Stage 7 — Steps 1 & 2)
- **Authentication (`401`) vs Authorization (`403`):**
  - **`401 Unauthorized`:** missing, invalid, or expired token (*"Who are you? Log in first!"*).
  - **`403 Forbidden`:** valid login, **but** wrong role (*"Customers can't delete products!"*).
- **Password hashing (`pwdlib[argon2]`) vs encryption:**
  - Hashing is **one-way** (cannot be decrypted back) and mixes a random per-user **salt** with memory-hard Argon2 math, so identical passwords store different hashes.
- **JWT tokens (`pyjwt`) + `SECRET_KEY`:**
  - Three dot-separated parts (`header.payload.signature`). Base64 payload (`sub`, `role`, `exp` in UTC) is readable—**never** put passwords inside it! Tampering breaks the signature verified by `.env`'s `SECRET_KEY` (generated via `secrets.token_hex(32)`).
- **OAuth2 & `/docs` Authorize (`python-multipart`):**
  - `OAuth2PasswordBearer(tokenUrl="/auth/login")` reads `Authorization: Bearer <token>` headers and enables the `/docs` padlock; login uses form fields via `OAuth2PasswordRequestForm`.
- **User table (`app/models.py`) & User schemas (`app/schemas.py`):**
  - `User` table (`users`): auto-generated `id`, `username` (`unique=True`, `nullable=False`), `hashed_password` (`nullable=False`), `role` (`default="customer"`).
  - Always use Python **`False`** (never `sqlalchemy.false`) for `nullable=False`.
  - **Keep DB queries & `Depends(get_db)` out of `schemas.py`:** FastAPI only injects `Depends` in route/dependency functions—duplicate-username checks belong in the router (`400`/`409`).
  - Use **`Literal["admin", "customer", "employee"]`** for strict role validation in Pydantic.
  - **Split Input vs Output schemas:** `UserCreate` accepts `password`; `UserResponse` (`ConfigDict(from_attributes=True)`) returns only `id`, `username`, `role` so `hashed_password` never leaks in responses; `Token` returns `access_token` and `token_type`.
- **Docker / `psql` reminder:** Start `docker start inventory-postgres` when resuming after a reboot; always pass `-d inventory_db` (`psql -U suku -d inventory_db`), since omitting `-d` makes `psql` look for a database matching your username (`suku`).

---

## 14. Security Engine & Auth Router (Stage 7 — Steps 3 & 4)
- **Security module (`app/auth.py`):**
  - Load `SECRET_KEY` from `.env` (crash at startup if missing) and convert `ACCESS_TOKEN_EXPIRE_MINUTES` via `int(...)` (env vars are strings).
  - Use `PasswordHash.recommended()` (`pwdlib` Argon2): `.hash(plain)` at register and `.verify(plain, hashed)` at login.
  - Use `OAuth2PasswordBearer(tokenUrl="/auth/login")` (not `OAuth2AuthorizationCodeBearer`) to extract `Bearer` tokens and power the `/docs` padlock.
  - **`create_access_token`:** use `data.copy()`, set `"exp"` with `datetime.timezone.utc` (never `time.timezone`!), and note `jwt.encode(..., algorithm=ALGORITHM)` takes a **string** while `jwt.decode(..., algorithms=[ALGORITHM])` takes a **list**.
  - **`get_current_user`:** decodes JWT inside `try / except jwt.InvalidTokenError`, reads `decoded.get("sub")`, queries live `User` in Postgres (so deleted/modified accounts fail), and raises `401` on any failure.
  - **`require_role(allowed_roles)` closure:** returns `role_checker` **without `()`** so `Depends(require_role([...]))` checks `current_user.role` per request (`403 Forbidden` if unauthorized).
- **Auth endpoints (`app/routers/auth.py`):**
  - `POST /auth/register` (`response_model=UserResponse`): checks duplicate username (`400`), hashes password, saves `User`, and strips `hashed_password` from the response.
  - `POST /auth/login` (`response_model=Token`): uses `OAuth2PasswordRequestForm` (`username`, `password`, plus optional `grant_type`, `scopes`, `client_id`, `client_secret`), returns the same vague `401` for wrong user or wrong password, and returns `{"access_token": ..., "token_type": "Bearer"}`.
- **Q&A from building `auth.py` & `routers/auth.py`:**
  - *`db: Session = Depends(get_db)` vs `form_data: OAuth2PasswordRequestForm = Depends()`:* `:` is only a type hint; `=` is FastAPI's `Depends` hook. Leaving `Depends()` empty tells FastAPI to use the left-hand type (`OAuth2PasswordRequestForm`) directly—which only parses/validates form fields, while `db` is still needed to check Postgres & password hash.
  - *Why `headers={"WWW-Authenticate": "Bearer"}` on `401`?* Standard HTTP/OAuth2 header telling clients the endpoint expects a `Bearer` token.

---

## 15. Current Status & Next Step
- **Done:** Stages 1–6 and Stage 7 Steps 1–4 (`models.py`, `schemas.py`, `auth.py`, `routers/auth.py`, wired in `main.py`).
- **Next:** **Stage 7, Step 5 — Protect routes by role:** attach `Depends(require_role([...]))` to `products.py` and `inventory.py`, test the `/docs` **Authorize** padlock with `admin`/`employee`/`customer` accounts, then move to **Stage 8 (Concurrency, Redis Caching & Docker)**!
