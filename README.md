# DONE — To-Do Card Management App

> A purple-themed, full-stack to-do card manager built for API testing practice.
> Tech: Python · Flask · SQLite · Vanilla JS · HTML/CSS
> Cost: **₹0 — 100% free, open-source tools only.**

---

## Project Structure

```
todoapp/
├── backend/
│   ├── app.py            ← Flask server (all API routes)
│   ├── requirements.txt  ← Python dependencies
│   └── todoapp.db        ← SQLite database (auto-created on first run)
├── frontend/
│   ├── index.html        ← Login page
│   ├── css/style.css     ← Global stylesheet (purple theme)
│   ├── js/api.js         ← API client + shared utilities
│   └── pages/
│       ├── register.html ← Registration page
│       └── home.html     ← Main card management page
├── start_backend.sh      ← One-click backend starter
└── README.md             ← This file
```

---

## Quick Start

### Step 1 — Install dependencies (one time only)

```bash
# Make sure Python3 and pip are installed
sudo apt update && sudo apt install -y python3 python3-pip

# Install Python libraries
pip install --break-system-packages flask flask-jwt-extended flask-cors bcrypt
```

### Step 2 — Start the backend

```bash
cd todoapp
chmod +x start_backend.sh
./start_backend.sh
# OR directly:
cd backend && python3 app.py
```

You'll see: `🚀 Starting server on http://localhost:5000`

### Step 3 — Open the frontend

Open a new terminal or file manager and open:
```
todoapp/frontend/index.html
```
(Double-click it, or drag into Firefox/Chrome)

> **Note:** The frontend talks to `http://localhost:5000`. Keep the backend running.

---

## Full API Reference (for testing)

Base URL: `http://localhost:5000/api`

### Authentication

| Method | Endpoint                  | Auth | Body / Params                      | Notes |
|--------|---------------------------|------|------------------------------------|-------|
| POST   | /auth/register            | —    | full_name, email, phone, age, gender, username, password | Returns JWT |
| POST   | /auth/login               | —    | username, password                 | Returns JWT |
| GET    | /auth/me                  | ✅   | —                                  | Current user profile |
| POST   | /auth/suggest-username    | —    | full_name                          | Returns suggested username |
| POST   | /auth/check-unique        | —    | field (email/phone/username), value | Returns {taken: bool} |

### Cards

| Method | Endpoint                  | Auth | Body / Params        | Notes |
|--------|---------------------------|------|----------------------|-------|
| GET    | /cards                    | ✅   | ?q=search_term       | All user cards |
| POST   | /cards                    | ✅   | title?, body?, color? | Create card |
| GET    | /cards/:id                | ✅   | —                    | Single card |
| PUT    | /cards/:id                | ✅   | title?, body?, color? | Update card |
| PATCH  | /cards/:id/star           | ✅   | —                    | Toggle starred |
| PATCH  | /cards/:id/pin            | ✅   | —                    | Toggle pinned |
| DELETE | /cards/:id                | ✅   | —                    | Delete card |
| GET    | /cards/:id/history        | ✅   | ?from=ISO&to=ISO     | Change log |
| GET    | /health                   | —    | —                    | Server status check |

### Using JWT in requests

After login/register, you get a token. Add it to every protected request:
```
Authorization: Bearer <your_token_here>
```

---

## API Testing Guide (Postman / curl / Thunder Client)

### 1. Health Check (Smoke Test)
```bash
curl http://localhost:5000/api/health
# Expected: {"message": "ok", "status": "running"}
```

### 2. Register a user
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Ada Lovelace",
    "email": "ada@gmail.com",
    "phone": "9876543210",
    "age": 25,
    "gender": "female",
    "username": "ada_l",
    "password": "secure123"
  }'
```

### 3. Login
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "ada_l", "password": "secure123"}'
# Save the token from the response!
```

### 4. Create a card (replace TOKEN)
```bash
TOKEN="eyJ..."   # paste your token here
curl -X POST http://localhost:5000/api/cards \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "My First Card", "body": "Hello world!"}'
```

### 5. Get all cards
```bash
curl http://localhost:5000/api/cards \
  -H "Authorization: Bearer $TOKEN"
```

### 6. Search cards
```bash
curl "http://localhost:5000/api/cards?q=first" \
  -H "Authorization: Bearer $TOKEN"
```

### 7. Update a card
```bash
CARD_ID="..."   # from step 4 or 5 response
curl -X PUT http://localhost:5000/api/cards/$CARD_ID \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated Title", "body": "New content here."}'
```

### 8. Star a card (toggle)
```bash
curl -X PATCH http://localhost:5000/api/cards/$CARD_ID/star \
  -H "Authorization: Bearer $TOKEN"
```

### 9. Get card history
```bash
curl http://localhost:5000/api/cards/$CARD_ID/history \
  -H "Authorization: Bearer $TOKEN"
```

### 10. Delete a card
```bash
curl -X DELETE http://localhost:5000/api/cards/$CARD_ID \
  -H "Authorization: Bearer $TOKEN"
```

---

## Testing Scenarios Checklist

### ✅ Unit Testing
- [ ] `POST /auth/suggest-username` with various names
- [ ] `POST /auth/check-unique` for each field
- [ ] Validation: age < 14, age > 150
- [ ] Validation: non-gmail email
- [ ] Validation: phone != 10 digits

### 🔲 Boundary Testing
| Field | Values to test |
|-------|---------------|
| Age   | 13 (reject), 14 (accept), 150 (accept), 151 (reject) |
| Phone | 9 digits (reject), 10 digits (accept), 11 digits (reject) |
| Title | empty (valid), 100 chars (valid), 101 chars (reject at UI level) |

### ❌ Negative Testing
- Login with wrong password → expect 401
- Login with non-existent user → expect 401
- GET /cards without token → expect 401
- Register duplicate email → expect 409 with specific message
- Register duplicate username → expect 409
- GET /cards/:id with wrong user's token → expect 404
- DELETE /cards/nonexistent-id → expect 404

### 🔗 Integration Testing
- Register → Login → Create Card → Get Card → Update Card → Delete Card
- Register → Login → Create 5 cards → Search → Star → Check Highlights tab → Unstar
- Create card → Edit → Check history shows 2 entries (created + updated)
- Pin card → Get /cards → Verify is_pinned=1 in response

### 🌫️ Smoke Testing (after each change)
1. `GET /api/health` → 200 OK
2. Register new user → 201
3. Login → 200, token returned
4. Create card → 201
5. Get cards → 200, card in list

### 🎯 Acceptance Testing (end-to-end user story)
1. Open app → see login page
2. Click Register → fill form → submit → redirected to home
3. Click + FAB → fill card → Create → card appears in grid
4. Hover card → see ⋯ button
5. Click ⋯ → Edit → change title → Save → card updated
6. Click ⋯ → Highlight → card gets ⭐ badge
7. Switch to Highlights tab → card visible
8. Click ⋯ → History → see "created" and "updated" and "starred" entries
9. Click ⋯ → Share → Copy Text → paste in text editor
10. Click ⋯ → Delete → confirm → card gone

---

## Tech Decisions (why these)

| Choice | Reason |
|--------|--------|
| Python + Flask | Lightweight, no compilation needed on Linux, works on old hardware |
| SQLite | Zero-config, no separate DB server, perfect for dev/testing |
| JWT | Stateless auth, easy to test manually with Postman/curl |
| Vanilla JS | No build step, open in browser directly |
| No npm/Node for backend | sqlite3 npm module requires native compilation (fails on some setups) |
| bcrypt | Industry-standard password hashing, available as pure Python |

---

## Troubleshooting

**"Flask not found"**
```bash
pip install --break-system-packages flask flask-jwt-extended flask-cors bcrypt
```

**"Address already in use" (port 5000)**
```bash
kill $(lsof -t -i:5000)
# then restart
```

**CORS error in browser**
Make sure backend is running on `localhost:5000`. The Flask app has CORS enabled for all origins.

**Cards not loading**
Open browser DevTools (F12) → Network tab → check if requests to `localhost:5000` are getting responses.

---

*Built with 💜 for API testing practice. Go break things — that's how you learn!*
