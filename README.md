# StyleStack

A server-rendered digital wardrobe application built with Flask, Jinja2, SQLite, HTML, CSS and vanilla JavaScript.

## Run on Windows PowerShell

    py -m venv .venv
    .\\.venv\\Scripts\\Activate.ps1
    pip install -r requirements.txt
    $env:SECRET_KEY = 'replace-with-a-long-random-secret'
    py run.py

Open http://127.0.0.1:5000. SQLite initializes automatically in the Flask instance directory. Clothing images are stored locally under the instance uploads directory.

## Tests

    pytest -q

## Security and project constraints
- No external APIs or integrations, React, Node backend, Axios or Fetch.
- Passwords are stored as secure hashes; database writes use parameterized SQL.
- Private routes and wardrobe/outfit records are scoped to the signed-in user.
- State-changing forms use session-bound CSRF tokens.
- Upload names are randomized and extensions/size are restricted.

## Priya foundation implementation
Registration, login/logout, SQLite persistence, wardrobe listing/add/delete, local image upload, search/category filtering, and outfit creation/deletion are implemented on the Priya feature branch. Profile editing, wishlist CRUD, clothing edit/detail, content-based image inspection and expanded tests remain follow-up work. Ashwini and Dhivya feature modules are intentionally separate.
