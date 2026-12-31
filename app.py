
from flask import Flask, request, jsonify, render_template_string  # pyright: ignore[reportMissingImports]
import sqlite3

app = Flask(__name__)
DATABASE = "tasks.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            assignee TEXT DEFAULT '',
            status TEXT DEFAULT 'Pending'
        )
    """)
    conn.commit()
    conn.close()


HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>TaskFlow - Business Manager</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #f4f6fb;
            color: #20243a;
        }
        header {
            background: #24245b;
            color: white;
            padding: 22px 7%;
        }
        header h1 { margin: 0; }
        header p { margin-bottom: 0; color: #d6d6ed; }
        main {
            max-width: 1000px;
            margin: 35px auto;
            padding: 0 20px;
        }
        .card {
            background: white;
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 22px;
            box-shadow: 0 3px 15px #0000000b;
        }
        input, textarea, select {
            width: 100%;
            padding: 12px;
            margin: 8px 0 15px;
            border: 1px solid #d9dce7;
            border-radius: 7px;
            font-size: 15px;
        }
        button {
            background: #5145d8;
            color: white;
            padding: 11px 18px;
            border: none;
            border-radius: 7px;
            cursor: pointer;
            margin: 4px;
        }
        button:hover { background: #3930aa; }
        .delete { background: #d94343; }
        .task {
            border: 1px solid #e6e7ef;
            padding: 16px;
            margin-top: 12px;
            border-radius: 8px;
        }
        .task h3 { margin-top: 0; }
        .status { color: #5145d8; font-weight: bold; }
        .stats { display: flex; gap: 15px; flex-wrap: wrap; }
        .stat {
            flex: 1;
            min-width: 120px;
            background: #f0efff;
            padding: 18px;
            border-radius: 9px;
        }
        .stat strong { display: block; font-size: 27px; }
    </style>
</head>
<body>
<header>
    <h1>TaskFlow</h1>
    <p>Business Operations & Task Management</p>
</header>

<main>
    <section class="card">
        <h2>Dashboard Overview</h2>
        <div class="stats">
            <div class="stat">Total Tasks<strong id="total">0</strong></div>
            <div class="stat">Pending<strong id="pending">0</strong></div>
            <div class="stat">Completed<strong id="completed">0</strong></div>
        </div>
    </section>

    <section class="card">
        <h2>Create a New Task</h2>
        <form id="taskForm">
            <label>Task title</label>
            <input id="title" placeholder="Enter task title" required>

            <label>Description</label>
            <textarea id="description" placeholder="Describe the task"></textarea>

            <label>Assign to</label>
            <input id="assignee" placeholder="Employee name">

            <button type="submit">Add Task</button>
        </form>
    </section>

    <section class="card">
        <h2>All Tasks</h2>
        <div id="tasks">Loading tasks...</div>
    </section>
</main>

<script>
async function loadTasks() {
    const response = await fetch('/api/tasks');
    const tasks = await response.json();

    document.getElementById('total').textContent = tasks.length;
    document.getElementById('pending').textContent =
        tasks.filter(t => t.status === 'Pending').length;
    document.getElementById('completed').textContent =
        tasks.filter(t => t.status === 'Completed').length;

    const container = document.getElementById('tasks');

    if (!tasks.length) {
        container.textContent = 'No tasks yet. Create your first task!';
        return;
    }

    container.innerHTML = '';

    tasks.forEach(task => {
        const div = document.createElement('div');
        div.className = 'task';

        const heading = document.createElement('h3');
        heading.textContent = task.title;

        const description = document.createElement('p');
        description.textContent = task.description || 'No description';

        const assignee = document.createElement('p');
        assignee.textContent = 'Assigned to: ' + (task.assignee || 'Unassigned');

        const status = document.createElement('p');
        status.className = 'status';
        status.textContent = 'Status: ' + task.status;

        const select = document.createElement('select');
        ['Pending', 'In Progress', 'Completed'].forEach(s => {
            const option = document.createElement('option');
            option.value = s;
            option.textContent = s;
            option.selected = s === task.status;
            select.appendChild(option);
        });

        select.addEventListener('change', () =>
            updateTask(task.id, {status: select.value})
        );

        const edit = document.createElement('button');
        edit.textContent = 'Edit';
        edit.onclick = () => editTask(task);

        const remove = document.createElement('button');
        remove.textContent = 'Delete';
        remove.className = 'delete';
        remove.onclick = () => deleteTask(task.id);

        div.append(heading, description, assignee, status, select, edit, remove);
        container.appendChild(div);
    });
}

document.getElementById('taskForm').addEventListener('submit', async e => {
    e.preventDefault();

    const data = {
        title: document.getElementById('title').value,
        description: document.getElementById('description').value,
        assignee: document.getElementById('assignee').value
    };

    const response = await fetch('/api/tasks', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    });

    if (response.ok) {
        e.target.reset();
        loadTasks();
    } else {
        alert('Could not create task.');
    }
});

async function updateTask(id, data) {
    await fetch('/api/tasks/' + id, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    });
    loadTasks();
}

function editTask(task) {
    const title = prompt('Edit task title:', task.title);
    if (title === null || !title.trim()) return;

    const description = prompt('Edit description:', task.description);
    if (description === null) return;

    const assignee = prompt('Edit assignee:', task.assignee);
    if (assignee === null) return;

    updateTask(task.id, {
        title: title.trim(),
        description,
        assignee
    });
}

async function deleteTask(id) {
    if (!confirm('Delete this task?')) return;

    await fetch('/api/tasks/' + id, {method: 'DELETE'});
    loadTasks();
}

loadTasks();
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    conn = get_db()
    tasks = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(task) for task in tasks])


@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()

    if not title:
        return jsonify({"error": "Title is required"}), 400

    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO tasks (title, description, assignee) VALUES (?, ?, ?)",
        (title, data.get("description", ""),
         data.get("assignee", ""))
    )
    conn.commit()
    task_id = cursor.lastrowid
    conn.close()

    return jsonify({"message": "Task created", "id": task_id}), 201


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    allowed = {"title", "description", "assignee", "status"}

    conn = get_db()
    task = conn.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()

    if task is None:
        conn.close()
        return jsonify({"error": "Task not found"}), 404

    for field in allowed:
        if field in data:
            value = data[field]
            if field == "title":
                value = str(value).strip()
                if not value:
                    conn.close()
                    return jsonify({"error": "Title cannot be empty"}), 400
            if field == "status" and value not in [
                "Pending", "In Progress", "Completed"
            ]:
                conn.close()
                return jsonify({"error": "Invalid status"}), 400

            conn.execute(
                f"UPDATE tasks SET {field} = ? WHERE id = ?",
                (value, task_id)
            )

    conn.commit()
    conn.close()
    return jsonify({"message": "Task updated"})


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    conn = get_db()
    cursor = conn.execute(
        "DELETE FROM tasks WHERE id = ?", (task_id,)
    )
    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({"message": "Task deleted"})


if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=5000, debug=False)
