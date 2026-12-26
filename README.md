# Iris FloraSpec Pro – Botanical AI

A Streamlit demonstration application for Iris flower species classification.

## Features

- User registration and login
- SQLite database for local user accounts
- PBKDF2-HMAC-SHA256 password hashing with a unique salt per user
- Iris species prediction using a Random Forest classifier
- Specimen image upload or live camera capture
- Petal length and petal width measurement sliders
- Prediction result and botanical report
- Streamlit sidebar controls for reset and logout

## Technology stack

- Python
- Streamlit
- scikit-learn
- SQLite
- Pillow

## Project files

```text
iris-floraspec/
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Run locally

1. Install Python 3.10 or later.
2. Open a terminal in this project folder.
3. (Optional but recommended) Create and activate a virtual environment.

   **Windows**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the application:

   ```bash
   streamlit run app.py
   ```

6. Open the local URL shown in the terminal, usually `http://localhost:8501`.
7. Select **Register** in the sidebar to create an account, then log in.

## Important implementation note

This is a demonstration classifier trained on scikit-learn's built-in Iris dataset.
The current interface accepts an image as a specimen reference, but it does **not**
analyze image pixels or automatically measure the flower. The prediction uses the
four numeric Iris features. In this version, sepal length and sepal width are fixed
at 5.8 cm and 3.0 cm; the user enters petal length and petal width with sliders.

For a research-grade image-classification project, a separately trained computer
vision model and a labeled flower-image dataset would be required.

## Data and model

The app loads the Iris dataset through `sklearn.datasets.load_iris()` and trains
a `RandomForestClassifier` with 100 trees and `random_state=42` when the app starts.
The trained model is cached during the Streamlit session.

## Local database

The app creates `users.db` automatically when it first runs. This file stores
registered usernames and password hashes. It is created locally and is excluded
from Git by `.gitignore`.

For a public production deployment, use a managed database, HTTPS, secure session
management, rate limiting, and appropriate secrets management. Do not commit
real user databases or credentials to GitHub.
