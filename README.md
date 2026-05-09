# ⚡ TaskFlow — Task Management System

A full-stack task management web application built with Flask, PostgreSQL, WebSockets, Pandas & NumPy.

---

## Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Backend     | Python 3.10+, Flask               |
| Database    | PostgreSQL                        |
| Real-time   | Flask-SocketIO (WebSockets)       |
| Analytics   | Pandas, NumPy                     |
| Frontend    | HTML, CSS, Vanilla JS             |
| Auth        | Flask sessions, Werkzeug hashing  |

---

## Features

- User registration, login, logout
- Add, edit, delete, view tasks
- Each task has: title, description, priority, status, created date
- Analytics dashboard (Pandas + NumPy): total, completed, pending, completion %, priority breakdown, trend
- Live WebSocket notifications when tasks are added/updated/deleted
- Responsive UI with custom theme

---

## Project Structure

```
taskflow/
├── app.py              # Flask app + REST API + WebSocket events
├── analytics.py        # Pandas & NumPy analytics module
├── schema.sql          # PostgreSQL database schema
├── requirements.txt    # Python dependencies
├── templates/
│   ├── base.html       # Base layout with navbar + WebSocket toast
│   ├── login.html      # Login page
│   ├── register.html   # Registration page
│   ├── dashboard.html  # Main task dashboard
│   └── analytics.html  # Analytics page
└── static/
    ├── css/
    │   └── theme.css   # Full theme stylesheet
    └── js/
        └── main.js     # WebSocket client handler
```

---

## Setup Instructions

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd taskflow
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux / Mac
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL

Make sure PostgreSQL is installed and running, then:

```bash
# Create the database
psql -U postgres -c "CREATE DATABASE taskflow;"

# Run the schema
psql -U postgres -d taskflow -f schema.sql
```

### 5. Configure environment variables (optional)

By default the app connects to `localhost` with user `postgres` and password `postgres`.
Override with environment variables if needed:

```bash
export DB_HOST=localhost
export DB_NAME=taskflow
export DB_USER=postgres
export DB_PASSWORD=yourpassword
export DB_PORT=5432
export SECRET_KEY=your-secret-key
```

### 6. Run the app

```bash
python app.py
```

Visit **http://localhost:5000**

---

## REST API Endpoints

| Method | Endpoint              | Description         |
|--------|-----------------------|---------------------|
| POST   | `/login`              | Login               |
| POST   | `/register`           | Register            |
| GET    | `/logout`             | Logout              |
| GET    | `/api/tasks`          | Get all tasks       |
| POST   | `/api/tasks`          | Add a task          |
| PUT    | `/api/tasks/<id>`     | Update a task       |
| DELETE | `/api/tasks/<id>`     | Delete a task       |
| GET    | `/api/analytics`      | Get analytics data  |

---

## WebSocket Events

| Event          | Direction      | Description                     |
|----------------|----------------|---------------------------------|
| `connect`      | Server → Client| Confirms WS connection          |
| `task_added`   | Server → Client| Fires when a task is created    |
| `task_updated` | Server → Client| Fires when a task is updated    |
| `task_deleted` | Server → Client| Fires when a task is deleted    |

---

## Database Schema

See `schema.sql` for full schema. Two tables:

- **users** — id, username, email, password_hash, created_at
- **tasks** — id, user_id (FK), title, description, priority, status, created_at

---

## Screenshots

> Record your demo video and add screenshots here.

---

## Author

Built as part of a Python Flask assignment.
