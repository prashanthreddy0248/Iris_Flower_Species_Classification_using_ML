import hashlib
import hmac
import secrets
import sqlite3
import time

import streamlit as st
from PIL import Image
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier


# ---------------------------------------------------------
# DATABASE AND AUTHENTICATION
# ---------------------------------------------------------
DB_PATH = "users.db"


def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            )
            """
        )


def hash_password(password: str, salt: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200_000,
    )
    return digest.hex()


def register_user(username: str, password: str) -> bool:
    username = username.strip()
    if not username or not password:
        return False

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
                (username, password_hash, salt),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def login_user(username: str, password: str) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()

    if row is None:
        return False

    stored_hash, salt = row
    entered_hash = hash_password(password, salt)
    return hmac.compare_digest(stored_hash, entered_hash)


initialize_database()


# ---------------------------------------------------------
# STREAMLIT PAGE CONFIGURATION AND SESSION STATE
# ---------------------------------------------------------
st.set_page_config(
    page_title="Iris FloraSpec | Botanical AI",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULTS = {
    "logged_in": False,
    "username": "",
    "step": "upload",
    "prediction": None,
    "last_measurements": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------------------------------------------
# CUSTOM STYLING
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp {
        background: #f8f9fa;
    }
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    div.stButton > button {
        border-radius: 7px;
        min-height: 2.6rem;
        font-weight: 600;
    }
    .hero {
        padding: 1rem 0 1.3rem 0;
    }
    .small-note {
        color: #6b7280;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# MODEL
# ---------------------------------------------------------
@st.cache_resource
def load_expert_model():
    iris = load_iris()
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
    )
    model.fit(iris.data, iris.target)
    return model, iris.target_names


model, target_names = load_expert_model()


SPECIES_INFO = {
    "setosa": [
        "Usually has relatively short petals compared with the other Iris species.",
        "Often distinguishable by its small petal measurements.",
        "The model uses all four Iris measurements for classification.",
    ],
    "versicolor": [
        "Typically has intermediate petal measurements.",
        "Its measurements can overlap with those of other Iris species.",
        "The model uses all four Iris measurements for classification.",
    ],
    "virginica": [
        "Often has larger petal measurements than the other Iris species.",
        "Its measurements can overlap with those of other Iris species.",
        "The model uses all four Iris measurements for classification.",
    ],
}


# ---------------------------------------------------------
# LOGIN AND REGISTRATION PAGE
# ---------------------------------------------------------
if not st.session_state.logged_in:
    st.title("🌸 Iris FloraSpec Pro")
    st.subheader("Secure Access Portal")

    menu = st.sidebar.selectbox("Menu", ["Login", "Register"])

    if menu == "Register":
        st.subheader("Create New Account")
        new_user = st.text_input("Username", key="register_username")
        new_pass = st.text_input(
            "Password",
            type="password",
            key="register_password",
        )
        confirm_pass = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password",
        )

        if st.button("Register", type="primary"):
            if not new_user.strip() or not new_pass:
                st.error("Please enter a username and password.")
            elif len(new_pass) < 8:
                st.error("Use a password with at least 8 characters.")
            elif new_pass != confirm_pass:
                st.error("Passwords do not match.")
            elif register_user(new_user, new_pass):
                st.success("Registration successful. Please log in.")
            else:
                st.error("Username already exists.")

    else:
        st.subheader("Login to Continue")
        username = st.text_input("Username", key="login_username")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )

        if st.button("Login", type="primary"):
            if login_user(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username.strip()
                st.session_state.step = "upload"
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid username or password.")

    st.stop()


# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.title("Settings")
    st.info("System Version: 2.1.0-PRO")
    st.success(f"Logged in as: {st.session_state.username}")

    if st.button("Reset Application", use_container_width=True):
        st.session_state.step = "upload"
        st.session_state.prediction = None
        st.session_state.last_measurements = None
        st.rerun()

    if st.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.step = "upload"
        st.session_state.prediction = None
        st.rerun()

    st.divider()
    st.caption("Developed for Botanical Research Labs.")


# ---------------------------------------------------------
# MAIN APPLICATION HEADER
# ---------------------------------------------------------
st.title("🌸 Iris FloraSpec Pro")
st.caption("Botanical AI | Iris Species Identification")
st.divider()


# ---------------------------------------------------------
# STEP 1: SPECIMEN INPUT AND PREDICTION
# ---------------------------------------------------------
if st.session_state.step in ("upload", "result"):
    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        st.subheader("Field Input")
        source = st.radio(
            "Input Method",
            ["Digital Upload", "Live Camera"],
            horizontal=True,
        )

        img_file = None
        if source == "Live Camera":
            img_file = st.camera_input("Capture Specimen")
        else:
            img_file = st.file_uploader(
                "Upload Image",
                type=["jpg", "jpeg", "png"],
                help="Upload a clear photograph of an Iris flower specimen.",
            )

        if img_file is not None:
            try:
                specimen_image = Image.open(img_file)
                st.image(
                    specimen_image,
                    caption="Uploaded specimen",
                    use_container_width=True,
                )
            except Exception:
                st.error("The selected file could not be opened as an image.")

    with right_col:
        st.subheader("Morphological Data")
        st.caption("Adjust the sliders using your specimen measurements.")

        petal_length = st.slider(
            "Measured Petal Length (cm)",
            min_value=1.0,
            max_value=8.0,
            value=4.0,
            step=0.1,
        )
        petal_width = st.slider(
            "Measured Petal Width (cm)",
            min_value=0.1,
            max_value=3.0,
            value=1.2,
            step=0.1,
        )

        st.info(
            "For this demonstration, sepal length and sepal width are set "
            "to 5.8 cm and 3.0 cm. The uploaded image is displayed as a "
            "specimen reference; this version does not extract measurements "
            "automatically from image pixels."
        )

        if st.button("Analyze Specimen", type="primary", use_container_width=True):
            if img_file is None:
                st.warning("Please upload or capture a specimen image first.")
            else:
                with st.spinner("Processing specimen and matching patterns..."):
                    time.sleep(0.5)
                    measurements = [[5.8, 3.0, petal_length, petal_width]]
                    pred_idx = int(model.predict(measurements)[0])
                    probabilities = model.predict_proba(measurements)[0]

                    st.session_state.prediction = str(target_names[pred_idx])
                    st.session_state.last_measurements = {
                        "sepal_length": 5.8,
                        "sepal_width": 3.0,
                        "petal_length": petal_length,
                        "petal_width": petal_width,
                        "confidence": float(probabilities[pred_idx]),
                    }
                    st.session_state.step = "result"
                    st.rerun()

    if st.session_state.step == "result" and st.session_state.prediction:
        st.divider()
        species = st.session_state.prediction
        st.subheader("Identification Result")
        st.success(f"Predicted Iris Species: {species.capitalize()}")

        details = st.session_state.last_measurements
        if details:
            st.metric(
                "Model confidence",
                f"{details['confidence'] * 100:.1f}%",
            )
            st.caption(
                "Confidence is the Random Forest model's predicted class "
                "probability, not a guarantee of identification accuracy."
            )

        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Petal length", f"{petal_length:.1f} cm")
        col_b.metric("Petal width", f"{petal_width:.1f} cm")
        col_c.metric("Predicted class", species.capitalize())

        if st.button("View Botany Report", type="primary"):
            st.session_state.step = "info"
            st.rerun()


# ---------------------------------------------------------
# STEP 2: BOTANICAL REPORT
# ---------------------------------------------------------
elif st.session_state.step == "info":
    species = st.session_state.prediction or "unknown"
    st.header(f"Botany Report: Iris {species.capitalize()}")

    st.markdown(
        f"**Classification:** Plantae > Angiosperms > Iridaceae > "
        f"Iris > **{species.capitalize()}**"
    )

    with st.expander("Species Characteristics", expanded=True):
        for line in SPECIES_INFO.get(species, ["No species details available."]):
            st.markdown(f"- {line}")

    details = st.session_state.last_measurements
    if details:
        st.subheader("Recorded Measurements")
        st.write(
            f"- Sepal length: {details['sepal_length']:.1f} cm\n"
            f"- Sepal width: {details['sepal_width']:.1f} cm\n"
            f"- Petal length: {details['petal_length']:.1f} cm\n"
            f"- Petal width: {details['petal_width']:.1f} cm"
        )

    st.info(
        "Research note: Handle samples carefully to preserve petal structure "
        "for further analysis. This report is a demonstration generated from "
        "the supplied measurements."
    )

    report_col, back_col = st.columns(2)
    with report_col:
        if st.button("Return to Identification", use_container_width=True):
            st.session_state.step = "result"
            st.rerun()
    with back_col:
        if st.button("Back to Editor", use_container_width=True):
            st.session_state.step = "upload"
            st.rerun()
