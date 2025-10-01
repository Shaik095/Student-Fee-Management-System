import os
import uuid
import hashlib
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st


# ---------------------------
# Configuration
# ---------------------------
st.set_page_config(page_title="Student Fees Management", page_icon="💳", layout="wide")

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DATA_FILE = os.path.join(DATA_DIR, "fees_records.csv")
USERS_FILE = os.path.join(DATA_DIR, "users.csv")

# Single admin account email (change via env var SFM_ADMIN_EMAIL)
ADMIN_EMAIL = os.environ.get("SFM_ADMIN_EMAIL", "bharath.k9898@gmail.com").strip().lower()

# Fixed course options
COURSE_OPTIONS = [
    "Data Science",
    "Data Engineering",
    "DevOps",
    "Digital Marketing",
    "Gen AI",
    "Agentic AI",
    "React",
    "Payrolls",
    "Placement Offers",
    "Recordings",
    "Vendor Documents"
]


# ---------------------------
# Sound Notification HTML
# ---------------------------
def play_notification_sound():
    """Generate HTML/JS to play a notification sound"""
    sound_html = """
    <audio id="notification-sound" preload="auto">
        <source src="data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBTGH0fPTgjMGHm7A7+OZSA0OVKzo8rJlGwg+ltryy3ktBSh+zPLaizsIGGS37OihUBELTKXi8bllHAY2j9b0yo4+CRxuvu7mnkwODlKs6PKxZBwIPJPY8sZ5LgUme8rx3I4+CRhhs+zopVIRC0mi4PO0aB0HN4/W88uNPgkbbrzv6aFODw5Rq+jzr2UcCDyT2PLFeSwGJnnJ8dyNPwkaYLLs6KVSEQtJouDztmgdBzaP1vPKjT4JGm687+mhTg8PUKvn87FmHAg8lNjyxnksBS15yfHcjT8JGmCy7OilUhELSaLg87ZoHQc2j9b0y40+CRpuvO/poU4PD0+s5/OyZRwIPJTY8sZ5LAUuecnx3I0/CRpgsuzoVJIRC0mi4PO2aB0HNo/W9MqNPgkabrzv6aFODw9Pq+fzsmUcCDyU2PLGeSwFLnnJ8dyNPwkaYLLs6KVSEQtJouDztmgdBzaP1vTKjT4JGm687+mhTg8PUKvn87JlHAg8lNjyxnksBS55yfHcjT8JGmCy7OilUhELSKPg87ZoHQc2j9b0yo0+CRpuvO/poU4PD1Cr5/OyZRwIPJTY8sZ5LAUuecnx3I0/CRpgsuzoVJIRC0ij4PO2aB0HNo/W9MqNPgkabrzv6aFODw9Qq+fzsmUcCDyU2PLGeSwFLnnJ8dyNPwkaYLLs6KVSEQtIo+DztmgdBzaP1vTKjT4JGm687+mhTg8PUKvn87JlHAg8lNjyxnksBS55yfHcjT8JGmCy7OilUhELSKPg87ZoHQc2j9b0yo0+CRpuvO/poU4PD1Cr5/OyZRwIPJTY8sZ5LAUuecnx3I0/CRpgsuzoVJIRC0ij4PO2aB0HNo/W9MqNPgkabrzv6aFODw9Qq+fzsmUcCDyU2PLGdywFLnnJ8dyNPwkaYLLs6KVSEQtIo+DztmgdBzaP1vTKjT4JGm687+mhTg8PUKvn87JlHAg8lNjyxnksBS55yfHcjT8JGmCy7OilUhELSKPg87ZoHQc2j9b0yo0+CRpuvO/poU4PD1Cr5/OyZRwIPJTY8sZ5LAUuecnx3I0/CRpgsuzoVJIRC0ij4PO2aB0HNo/W9MqNPgkabrzv6aFODw9Qq+fzsmUcCDyU2PLGeSwFLnnJ8dyNPwkaYLLs6KVSEQtIo+DztmgdBzaP1vTKjT4JGm687+mhTg8PUKvn87JlHAg8lNjyxnksBS55yfHcjT8JGmCy7OilUhELSKPg87ZoHQc2j9b0yo0+CRpuvO/poU4PD1Cr5/OyZRwIPJTY8sZ5LAUuecnx3I0/CRpgsuzoVJIRC0ij4PO2aB0HNo/W9MqNPgkabrzv6aFODw9Qq+fzsmUcCDyU2PLGdywFLnnJ8dyNPw==" type="audio/wav">
    </audio>
    <script>
        const audio = document.getElementById('notification-sound');
        if (audio) {
            audio.play().catch(e => console.log('Audio play failed:', e));
        }
    </script>
    """
    st.components.v1.html(sound_html, height=0)


def check_installment_reminders():
    """Check for upcoming and overdue installments and show notifications"""
    if not is_authenticated():
        return
    
    all_df = load_all_records()
    user_email = st.session_state.get("user_email")
    
    # Admins see all reminders, regular users see only their own
    if is_admin(user_email):
        my_df = all_df
    else:
        my_df = all_df[all_df["admin_email"] == user_email] if not all_df.empty else all_df
    
    if my_df.empty:
        return
    
    today = datetime.now().date()
    upcoming_reminders = []
    overdue_reminders = []
    
    for _, row in my_df.iterrows():
        student_name = str(row.get("student_name", "Unknown"))
        course = str(row.get("course", ""))
        admin_email = str(row.get("admin_email", ""))
        n_inst = int(row.get("num_installments", 0) or 0)
        
        for i in range(1, n_inst + 1):
            status = str(row.get(f"installment_status_{i}", "Pending"))
            if status == "Paid":
                continue
            
            date_col = f"installment_date_{i}"
            due_raw = row.get(date_col) or (row.get("installment_date") if i == 1 else None)
            
            if not due_raw or pd.isna(due_raw):
                continue
            
            try:
                due_date = pd.to_datetime(due_raw, errors="coerce")
                if pd.isna(due_date):
                    continue
                due_date = due_date.date()
                
                amount = float(row.get(f"installment_amount_{i}", 0) or 0)
                
                # Check if overdue
                if due_date < today:
                    days_overdue = (today - due_date).days
                    overdue_reminders.append({
                        "student": student_name,
                        "course": course,
                        "admin": admin_email,
                        "installment": i,
                        "amount": amount,
                        "due_date": due_date,
                        "days": days_overdue
                    })
                # Check if due within next 7 days
                elif due_date <= today + timedelta(days=7):
                    days_until = (due_date - today).days
                    upcoming_reminders.append({
                        "student": student_name,
                        "course": course,
                        "admin": admin_email,
                        "installment": i,
                        "amount": amount,
                        "due_date": due_date,
                        "days": days_until
                    })
            except Exception:
                continue
    
    # Show notifications if there are reminders
    if overdue_reminders or upcoming_reminders:
        # Initialize session state for notification dismissal
        if "reminders_dismissed" not in st.session_state:
            st.session_state.reminders_dismissed = False
        
        if not st.session_state.reminders_dismissed:
            # Play sound notification
            play_notification_sound()
            
            # Show alert banner
            alert_container = st.container()
            with alert_container:
                if overdue_reminders:
                    with st.expander(f"🔴 {len(overdue_reminders)} OVERDUE Installment(s)!", expanded=True):
                        for reminder in overdue_reminders:
                            # Show admin email for admin view
                            admin_info = f"*Owner:* {reminder['admin']}\n\n" if is_admin(user_email) else ""
                            st.error(
                                f"{admin_info}"
                                f"{reminder['student']}** - {reminder['course']}\n\n"
                                f"Installment #{reminder['installment']}: ₹{reminder['amount']:,.0f}\n\n"
                                f"{reminder['days']} days overdue** (Due: {reminder['due_date'].strftime('%b %d, %Y')})"
                            )
                
                if upcoming_reminders:
                    with st.expander(f"🟡 {len(upcoming_reminders)} Upcoming Installment(s)", expanded=True):
                        for reminder in upcoming_reminders:
                            day_text = "TODAY" if reminder['days'] == 0 else f"in {reminder['days']} day(s)"
                            # Show admin email for admin view
                            admin_info = f"*Owner:* {reminder['admin']}\n\n" if is_admin(user_email) else ""
                            st.warning(
                                f"{admin_info}"
                                f"{reminder['student']}** - {reminder['course']}\n\n"
                                f"Installment #{reminder['installment']}: ₹{reminder['amount']:,.0f}\n\n"
                                f"Due *{day_text}* ({reminder['due_date'].strftime('%b %d, %Y')})"
                            )
                
                if st.button("✓ Dismiss Reminders", type="secondary"):
                    st.session_state.reminders_dismissed = True
                    st.rerun()
                
                st.markdown("---")


# ---------------------------
# User utilities
# ---------------------------
def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def ensure_users_file_exists() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(USERS_FILE):
        df = pd.DataFrame(columns=["email", "name", "password_hash", "created_at","role"])
        df.to_csv(USERS_FILE, index=False)
    else:
        try:
            df = pd.read_csv(USERS_FILE, dtype=str, engine="python", on_bad_lines="skip")
        except Exception:
            df = pd.DataFrame(columns=["email", "name", "password_hash", "created_at","role"])
        if "role" not in df.columns:
            df["role"] = "user"
            df.to_csv(USERS_FILE, index=False)


def load_users() -> pd.DataFrame:
    ensure_users_file_exists()
    try:
        return pd.read_csv(USERS_FILE, dtype=str, engine="python", on_bad_lines="skip")
    except Exception:
        return pd.DataFrame(columns=["email", "name", "password_hash", "created_at","role"])


def user_exists(email: str) -> bool:
    users = load_users()
    if users.empty:
        return False
    return email.strip().lower() in set(users["email"].str.lower())


def create_user(email: str, name: str, password: str) -> bool:
    email_norm = email.strip().lower()
    if not email_norm or not name.strip() or not password:
        return False
    if user_exists(email_norm):
        return False
    
    ensure_users_file_exists()
    
    # Create new user with correct column order
    new_user = pd.DataFrame([{
        "email": email_norm,
        "name": name.strip(),
        "password_hash": sha256(password),
        "role": "admin" if email_norm == ADMIN_EMAIL else "user",
        "created_at": datetime.utcnow().isoformat(),
    }])
    
    # Ensure columns are in the correct order before appending
    column_order = ["email", "name", "password_hash", "role", "created_at"]
    new_user = new_user[column_order]
    
    new_user.to_csv(USERS_FILE, mode="a", index=False, header=False)
    return True

def delete_user(email: str) -> bool:
    """Delete a user account and mark their records as 'deleted user'"""
    ensure_users_file_exists()
    users = load_users()
    if users.empty:
        return False
    
    email_norm = email.strip().lower()
    
    # Check if user exists
    if email_norm not in set(users["email"].str.lower()):
        return False
    
    # Remove the user
    users = users[users["email"].str.lower() != email_norm]
    
    # Save the updated users file
    users.to_csv(USERS_FILE, index=False)
    
    # Mark all records from this user as "deleted user"
    mark_records_as_deleted_user(email_norm)
    
    return True


def mark_records_as_deleted_user(email: str) -> None:
    """Mark all records from a deleted user"""
    ensure_data_file_exists()
    df = load_all_records()
    if df.empty:
        return
    
    mask = df["admin_email"] == email
    if mask.any():
        df.loc[mask, "admin_email"] = f"[DELETED USER] {email}"
        df.to_csv(DATA_FILE, index=False)

# ---------------------------
# Data helpers
# ---------------------------
def expected_data_columns() -> list:
    return [
        "record_id",
        "admin_email",
        "student_email",
        "student_name",
        "phone_number",
        "course",
        "fee_amount",
        "amount_received",
        "num_installments",
        "installment_date",
        "installment_date_1",
        "installment_date_2",
        "installment_date_3",
        "installment_date_4",
        "installment_date_5",
        "installment_amount_1",
        "installment_amount_2",
        "installment_amount_3",
        "installment_amount_4",
        "installment_amount_5",
        "installment_status_1",
        "installment_status_2",
        "installment_status_3",
        "installment_status_4",
        "installment_status_5",
        "created_at",
    ]

def ensure_data_file_exists() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=expected_data_columns())
        df.to_csv(DATA_FILE, index=False)
    else:
        df = pd.read_csv(DATA_FILE, dtype=str)
        changed = False
        if "phone_number" not in df.columns:
            df["phone_number"] = ""
            changed = True
        if "amount_received" not in df.columns:
            df["amount_received"] = "0"
            changed = True
        for k in range(1, 6):
            col = f"installment_date_{k}"
            if col not in df.columns:
                df[col] = ""
                changed = True
        for k in range(1, 6):
            col = f"installment_amount_{k}"
            if col not in df.columns:
                df[col] = "0"
                changed = True
        for k in range(1, 6):
            col = f"installment_status_{k}"
            if col not in df.columns:
                df[col] = "Pending"
                changed = True
        expected = expected_data_columns()
        present = [c for c in expected if c in df.columns]
        others = [c for c in df.columns if c not in expected]
        df = df[present + others]
        if changed or True:
            df.to_csv(DATA_FILE, index=False)


def load_all_records() -> pd.DataFrame:
    ensure_data_file_exists()
    try:
        df = pd.read_csv(DATA_FILE, dtype=str)
    except Exception:
        df = pd.DataFrame(columns=expected_data_columns())
    if not df.empty:
        with pd.option_context('mode.chained_assignment', None):
            df["fee_amount"] = pd.to_numeric(df["fee_amount"], errors="coerce")
            if "amount_received" in df.columns:
                df["amount_received"] = pd.to_numeric(df["amount_received"], errors="coerce")
            df["num_installments"] = pd.to_numeric(df["num_installments"], errors="coerce")
            try:
                df["installment_date"] = pd.to_datetime(df["installment_date"], errors="coerce")
            except Exception:
                pass
            for k in range(1, 6):
                col = f"installment_date_{k}"
                if col in df.columns:
                    try:
                        df[col] = pd.to_datetime(df[col], errors="coerce")
                    except Exception:
                        pass
            for k in range(1, 6):
                amt_col = f"installment_amount_{k}"
                if amt_col in df.columns:
                    df[amt_col] = pd.to_numeric(df[amt_col], errors="coerce")
            try:
                df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
            except Exception:
                pass
    return df


def append_record(row: dict) -> None:
    ensure_data_file_exists()
    header = list(pd.read_csv(DATA_FILE, nrows=0).columns)
    df = pd.DataFrame([row])
    for col in header:
        if col not in df.columns:
            df[col] = ""
    ordered_cols = header + [c for c in df.columns if c not in header]
    df = df[ordered_cols]
    df.to_csv(DATA_FILE, mode="a", index=False, header=False)


def update_record(record_id: str, updated_fields: dict) -> bool:
    ensure_data_file_exists()
    df = load_all_records()
    if df.empty:
        return False
    mask = df["record_id"] == record_id
    if not mask.any():
        return False
    for key, value in updated_fields.items():
        if key in df.columns:
            df.loc[mask, key] = value
    df.to_csv(DATA_FILE, index=False)
    return True


def delete_record(record_id: str) -> bool:
    ensure_data_file_exists()
    df = load_all_records()
    if df.empty:
        return False
    before = len(df)
    df = df[df["record_id"] != record_id]
    if len(df) == before:
        return False
    df.to_csv(DATA_FILE, index=False)
    return True


# ---------------------------
# Auth helpers
# ---------------------------
def is_authenticated() -> bool:
    return bool(st.session_state.get("auth", False))


def login(email: str, password: str) -> bool:
    users = load_users()
    if users.empty:
        return False
    email_norm = email.strip().lower()
    row = users[users["email"].str.lower() == email_norm]
    if row.empty:
        return False
    return sha256(password) == row.iloc[0]["password_hash"]


def get_user_display_name(email: str) -> str:
    users = load_users()
    row = users[users["email"].str.lower() == email.strip().lower()]
    if not row.empty:
        return str(row.iloc[0]["name"]) or email
    return email


def require_auth():
    if not is_authenticated():
        st.stop()


def is_admin(email: str) -> bool:
    users = load_users()
    row = users[users["email"].str.lower() == email.strip().lower()]
    if not row.empty:
        return str(row.iloc[0].get("role", "user")).lower() == "admin"
    return False


def set_user_role(target_email: str, new_role: str) -> bool:
    ensure_users_file_exists()
    users = load_users()
    if users.empty:
        return False
    mask = users["email"].str.lower() == target_email.strip().lower()
    if not mask.any():
        return False
    users.loc[mask, "role"] = new_role.strip().lower()
    users.to_csv(USERS_FILE, index=False)
    return True


def _summarize(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total": 0.0, "received": 0.0, "balance": 0.0}
    total = pd.to_numeric(df.get("fee_amount", 0), errors="coerce").fillna(0).sum()
    received = pd.to_numeric(df.get("amount_received", 0), errors="coerce").fillna(0).sum()
    balance = float(total - received)
    return {"total": float(total), "received": float(received), "balance": balance}


def summary_toolbar():
    all_df = load_all_records()
    user_email = st.session_state.get("user_email")
    my_df = all_df[all_df["admin_email"] == user_email] if not all_df.empty else all_df
    if not is_admin(user_email):
        mine = _summarize(my_df)
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Revenue", f"₹{mine['total']:.2f}")
        c2.metric("Amount Received", f"₹{mine['received']:.2f}")
        c3.metric("Balance", f"₹{mine['balance']:.2f}")

    if is_admin(user_email):
        st.markdown("---")
        st.subheader("Admin Dashboard")
        overall = _summarize(all_df)
        a1, a2, a3 = st.columns(3)
        a1.metric("Overall Total Revenue", f"₹{overall['total']:.2f}")
        a2.metric("Overall Received", f"₹{overall['received']:.2f}")
        a3.metric("Overall Balance", f"₹{overall['balance']:.2f}")

        with st.expander("All Users' Records", expanded=False):
            show = all_df.copy()
            if not show.empty:
                try:
                    show["installment_date"] = pd.to_datetime(show["installment_date"], errors="coerce").dt.date
                except Exception:
                    pass
            cols = [
                "admin_email",
                "student_email",
                "student_name",
                "phone_number",
                "course",
                "fee_amount",
                "amount_received",
                "num_installments",
                "installment_date",
            ] + [f"installment_date_{k}" for k in range(1, 6)] + ["created_at"]
            present_cols = [c for c in cols if c in show.columns]
            st.dataframe(show[present_cols].sort_values(by="created_at", ascending=False), use_container_width=True)

        with st.expander("Admin Tools — Manage Users", expanded=False):
            users = load_users().copy()
            if users.empty:
                st.info("No users yet.")
            else:
                # Display users table with correct column order
                st.markdown("*Current Users:*")
                display_cols = ["email", "name", "role", "created_at"]
                st.dataframe(users[display_cols].sort_values(by="created_at", ascending=False), use_container_width=True)
                
                st.markdown("---")
                st.subheader("Change User Role")
                tgt_email = st.text_input("User Email to change role", key="change_role_email")
                new_role = st.selectbox("New Role", options=["user", "admin"], index=0, key="new_role_select")
                if st.button("Update Role", key="update_role_btn"):
                    if not tgt_email.strip():
                        st.error("Please enter a user email.")
                    elif tgt_email.strip().lower() == st.session_state.get("user_email").strip().lower() and new_role == "user":
                        st.warning("You cannot demote yourself while logged in as admin.")
                    else:
                        if set_user_role(tgt_email, new_role):
                            st.success(f"Role updated for {tgt_email}.")
                            st.rerun()
                        else:
                            st.error("Failed to update role. User not found.")
                
                st.markdown("---")
                st.subheader("Delete User Account")
                st.warning("⚠ Warning: Deleting a user will mark all their records as '[DELETED USER]' but will NOT delete the records themselves.")
                del_email = st.text_input("User Email to delete", key="delete_user_email")
                confirm_delete = st.checkbox("I confirm I want to delete this user account", key="confirm_user_delete")
                
                if st.button("Delete User", type="secondary", disabled=not confirm_delete, key="delete_user_btn"):
                    if not del_email.strip():
                        st.error("Please enter a user email.")
                    elif del_email.strip().lower() == st.session_state.get("user_email").strip().lower():
                        st.error("You cannot delete your own account while logged in.")
                    else:
                        if delete_user(del_email):
                            st.success(f"✓ User '{del_email}' has been deleted successfully. Their records are now marked as [DELETED USER].")
                            st.rerun()
                        else:
                            st.error(f"Failed to delete user '{del_email}'. User not found.")


# ---------------------------
# UI Components
# ---------------------------
def sidebar_login():
    with st.sidebar:
        st.header("Access")
        if is_authenticated():
            user_email = st.session_state.get("user_email")
            user_name = get_user_display_name(user_email)
            st.success(f"Logged in as {user_name} ({user_email})")
            if is_admin(user_email):
                st.info("Admin")
            if st.button("Logout"):
                st.session_state.clear()
                st.rerun()
            st.markdown("---")
            st.caption("Use the main area to manage records.")
        else:
            tabs = st.tabs(["Login", "Register"])
            with tabs[0]:
                with st.form("login_form", clear_on_submit=False):
                    email = st.text_input("Email", placeholder="you@example.com")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Login")
                if submitted:
                    if login(email, password):
                        st.session_state["auth"] = True
                        st.session_state["user_email"] = email.strip().lower()
                        st.success("Login successful")
                        st.rerun()
                    else:
                        st.error("Invalid email or password")

            with tabs[1]:
                with st.form("register_form", clear_on_submit=True):
                    reg_name = st.text_input("Full Name")
                    reg_email = st.text_input("Email", placeholder="you@example.com")
                    colp1, colp2 = st.columns(2)
                    with colp1:
                        reg_password = st.text_input("Password", type="password")
                    with colp2:
                        reg_password2 = st.text_input("Confirm Password", type="password")
                    reg_submit = st.form_submit_button("Create Account")

                if reg_submit:
                    if not reg_name.strip() or not reg_email.strip() or not reg_password:
                        st.error("Please fill name, email and password.")
                    elif reg_password != reg_password2:
                        st.error("Passwords do not match.")
                    elif user_exists(reg_email):
                        st.error("Email already registered. Try logging in.")
                    else:
                        ok = create_user(reg_email, reg_name, reg_password)
                        if ok:
                            st.success("Account created. You can now login.")
                        else:
                            st.error("Failed to create account. Try again.")


def add_record_form():
    st.subheader("Add Student Fee Record")
    box = st.container(border=True)
    with box:
        # Basic info (outside form for dynamic updates)
        col1, col2 = st.columns(2)
        with col1:
            student_email = st.text_input("Student Email", placeholder="student@example.com", key="add_student_email")
        with col2:
            student_name = st.text_input("Student Name", key="add_student_name")

        colp, colc = st.columns(2)
        with colp:
            phone_number = st.text_input("Phone Number", placeholder="+91-XXXXXXXXXX", key="add_phone")
        with colc:
            course = st.selectbox("Course", options=COURSE_OPTIONS, key="add_course")

        fee_cols = st.columns([1, 1, 1])
        with fee_cols[0]:
            fee_amount = st.number_input("Total Fee Amount", min_value=0.0, step=100.0, format="%f", key="add_fee")
        with fee_cols[1]:
            manual_received = st.number_input("Amount Received", min_value=0.0, step=100.0, value=0.0, format="%f", key="add_received")
        with fee_cols[2]:
            num_installments = st.selectbox(
                "Number of Installments",
                options=[1, 2, 3, 4, 5],
                index=0,
                key="add_num_inst_selector",
            )

        st.markdown("---")
        st.caption(f"Configure {num_installments} Installment(s) Below:")

        # Dynamic installment fields
        ext_cols = st.columns(5)
        inst_dates = []
        inst_amounts = []
        inst_statuses = []
        
        for i in range(5):
            with ext_cols[i]:
                if i < num_installments:
                    st.markdown(f"Installment {i+1}")
                    inst_dates.append(st.date_input(f"Due Date", key=f"add_inst_date_{i+1}", label_visibility="collapsed"))
                    inst_amounts.append(
                        st.number_input(
                            f"Amount",
                            min_value=0.0,
                            step=100.0,
                            value=0.0,
                            format="%f",
                            key=f"add_inst_amt_{i+1}",
                            label_visibility="collapsed"
                        )
                    )
                    inst_statuses.append(
                        st.selectbox(
                            f"Status",
                            options=["Paid", "Pending", "Overdue"],
                            index=1,
                            key=f"add_inst_status_{i+1}",
                            label_visibility="collapsed"
                        )
                    )
                else:
                    inst_dates.append(None)
                    inst_amounts.append(0.0)
                    inst_statuses.append("Pending")

        # Calculate auto-received
        try:
            auto_received = float(
                sum(inst_amounts[i] for i in range(num_installments) if inst_statuses[i] == "Paid")
            )
        except Exception:
            auto_received = 0.0
        
        st.caption(f"Auto-calculated from Paid installments: ₹{auto_received:,.2f}")

        # Submit button
        if st.button("Submit Record", type="primary", use_container_width=True):
            if not student_email or not student_name or not course:
                st.error("Please fill in student email, name, and course.")
                return

            admin_email = st.session_state.get("user_email")
            record = {
                "record_id": str(uuid.uuid4()),
                "admin_email": admin_email,
                "student_email": student_email.strip().lower(),
                "student_name": student_name.strip(),
                "phone_number": phone_number.strip(),
                "course": course,
                "fee_amount": float(fee_amount),
                "amount_received": float(max(manual_received, auto_received)),
                "num_installments": int(num_installments),
                "installment_date": datetime.combine(inst_dates[0] or datetime.utcnow().date(), datetime.min.time()).isoformat() if num_installments >= 1 else "",
                **{f"installment_date_{i+1}": (datetime.combine(inst_dates[i], datetime.min.time()).isoformat() if inst_dates[i] else "") for i in range(5)},
                **{f"installment_amount_{i+1}": float(inst_amounts[i]) for i in range(5)},
                **{f"installment_status_{i+1}": inst_statuses[i] for i in range(5)},
                "created_at": datetime.utcnow().isoformat(),
            }
            try:
                append_record(record)
                st.success("Record saved successfully!")
                # Reset reminder dismissal so new reminders can show
                if "reminders_dismissed" in st.session_state:
                    st.session_state.reminders_dismissed = False
                st.rerun()
            except Exception as e:
                st.error(f"Failed to save record: {e}")


def my_records_view():
    st.subheader("My Records")
    all_df = load_all_records()
    admin_email = st.session_state.get("user_email")
    my_df = all_df[all_df["admin_email"] == admin_email] if not all_df.empty else all_df

    if my_df.empty:
        st.info("No records yet. Add a new record above.")
        return

    # Filters
    with st.expander("Filters", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            name_filter = st.text_input("Filter by Student Name contains")
        with col2:
            course_filter = st.text_input("Filter by Course contains")
        with col3:
            min_fee = st.number_input("Min Fee", min_value=0.0, step=100.0, value=0.0, format="%f")

    filtered = my_df.copy()
    if name_filter:
        filtered = filtered[filtered["student_name"].str.contains(name_filter, case=False, na=False)]
    if course_filter:
        filtered = filtered[filtered["course"].str.contains(course_filter, case=False, na=False)]
    if min_fee and not pd.isna(min_fee):
        try:
            filtered = filtered[pd.to_numeric(filtered["fee_amount"], errors="coerce") >= float(min_fee)]
        except Exception:
            pass

    # Prepare clean export data
    export_rows = []
    for _, row in filtered.iterrows():
        n_inst = int(row.get("num_installments", 0) or 0)
        installments_info = []
        for i in range(1, n_inst + 1):
            date_raw = row.get(f"installment_date_{i}") or (row.get("installment_date") if i == 1 else "")
            try:
                date_val = pd.to_datetime(date_raw, errors="coerce")
                date_str = date_val.strftime("%b %d") if pd.notna(date_val) else "-"
            except:
                date_str = "-"
            amount = float(row.get(f"installment_amount_{i}", 0) or 0)
            status = row.get(f"installment_status_{i}", "Pending")
            installments_info.append(f"Inst{i}: ₹{amount:,.0f} ({status}) - {date_str}")
        
        export_rows.append({
            "Student Email": row.get("student_email", ""),
            "Student Name": row.get("student_name", ""),
            "Phone Number": row.get("phone_number", ""),
            "Course": row.get("course", ""),
            "Fee Amount": float(row.get("fee_amount", 0) or 0),
            "Amount Received": float(row.get("amount_received", 0) or 0),
            "Number of Installments and Dates": " | ".join(installments_info),
            "Amount Status": f"Received: ₹{float(row.get('amount_received', 0) or 0):,.0f} / Total: ₹{float(row.get('fee_amount', 0) or 0):,.0f}"
        })
    
    export_df = pd.DataFrame(export_rows)
    
    # Export button
    if not export_df.empty:
        csv = export_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Clean CSV",
            data=csv,
            file_name=f"student_fees_clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
        st.markdown("---")

    # Card-style view
    def _badge(text: str, bg: str, fg: str = "#fff") -> str:
        return (
            f"<span style='background:{bg}; color:{fg}; padding:4px 10px; border-radius:999px; "
            f"font-size:12px; white-space:nowrap; font-weight:500;'>{text}</span>"
        )

    status_colors = {
        "paid": ("#22c55e", "#fff"),
        "pending": ("#f59e0b", "#fff"),
        "overdue": ("#ef4444", "#fff"),
    }

    if not filtered.empty:
        for _, row in filtered.iterrows():
            rid = str(row.get("record_id", ""))
            name = str(row.get("student_name", "-"))
            email = str(row.get("student_email", "-"))
            phone = str(row.get("phone_number", "-") or "-")
            course = str(row.get("course", "-"))
            total_fee = float(row.get("fee_amount", 0) or 0)
            amount_received = float(row.get("amount_received", 0) or 0)
            n = int(row.get("num_installments", 0) or 0)

            card = st.container(border=True)
            with card:
                # Header row
                top = st.columns([2, 2, 2, 1])
                with top[0]:
                    st.markdown(f"{name}")
                    st.caption(email)
                with top[1]:
                    st.markdown(f"{course}")
                    if phone != "-":
                        st.caption(f"📱 {phone}")
                with top[2]:
                    st.markdown(f"₹{total_fee:,.0f}")
                    st.caption(f"Received: ₹{amount_received:,.0f}")
                with top[3]:
                    st.markdown(_badge(f"{n} Installments", "#6366f1", "#fff"), unsafe_allow_html=True)

                st.markdown("---")

                # Installment rows
                for i in range(1, n + 1):
                    due_raw = row.get(f"installment_date_{i}") or (row.get("installment_date") if i == 1 else "")
                    due = "-"
                    try:
                        d = pd.to_datetime(due_raw, errors="coerce")
                        if pd.notna(d):
                            due = d.strftime("%b %d")
                    except Exception:
                        pass
                    amt = float(row.get(f"installment_amount_{i}") or 0)
                    status = str(row.get(f"installment_status_{i}") or "Pending")
                    status_l = status.lower()
                    bg, fg = status_colors.get(status_l, ("#6b7280", "#fff"))

                    inst_row = st.columns([0.8, 1.2, 0.8, 1.2, 1])
                    with inst_row[0]:
                        st.markdown(_badge(status, bg, fg), unsafe_allow_html=True)
                    with inst_row[1]:
                        st.markdown(f"₹{amt:,.0f}")
                    with inst_row[2]:
                        st.markdown(f"Due: {due}")
                    with inst_row[3]:
                        new_status = st.selectbox(
                            "",
                            options=["Paid", "Pending", "Overdue"],
                            index=["Paid", "Pending", "Overdue"].index(status if status in ["Paid", "Pending", "Overdue"] else "Pending"),
                            key=f"inst_status_{rid}_{i}",
                            label_visibility="collapsed",
                        )
                    with inst_row[4]:
                        if st.button("Update", key=f"inst_update_{rid}_{i}"):
                            updates = {f"installment_status_{i}": new_status}
                            # Recalculate amount received
                            auto_recv = 0.0
                            for k in range(1, n + 1):
                                st_k = new_status if k == i else (row.get(f"installment_status_{k}") or "Pending")
                                amt_k = float(row.get(f"installment_amount_{k}") or 0)
                                if st_k == "Paid":
                                    auto_recv += amt_k
                            manual_recv = float(row.get("amount_received", 0) or 0)
                            updates["amount_received"] = float(max(manual_recv, auto_recv))
                            if update_record(rid, updates):
                                st.success("Updated")
                                # Reset reminder dismissal
                                if "reminders_dismissed" in st.session_state:
                                    st.session_state.reminders_dismissed = False
                                st.rerun()
                            else:
                                st.error("Failed to update")

    # Edit/Delete section
    with st.expander("Edit or Delete a Record", expanded=False):
        options = filtered.sort_values(by="created_at", ascending=False)
        options["label"] = options.apply(lambda r: f"{r['student_name']} - {r['course']}", axis=1)
        
        selected = st.selectbox(
            "Select a record",
            options=options["record_id"],
            format_func=lambda rid: options.loc[options["record_id"] == rid, "label"].iloc[0]
            if not options.empty else rid,
        )
        
        if selected:
            rec = filtered[filtered["record_id"] == selected].iloc[0]
            
            ec1, ec2 = st.columns(2)
            with ec1:
                new_student_email = st.text_input("Student Email", value=str(rec["student_email"]), key=f"edit_email_{selected}")
                new_student_name = st.text_input("Student Name", value=str(rec["student_name"]), key=f"edit_name_{selected}")
                new_phone = st.text_input("Phone Number", value=str(rec.get("phone_number", "")), key=f"edit_phone_{selected}")
                new_course = st.selectbox(
                    "Course",
                    options=COURSE_OPTIONS,
                    index=max(0, COURSE_OPTIONS.index(str(rec["course"])) if str(rec["course"]) in COURSE_OPTIONS else 0),
                    key=f"edit_course_{selected}"
                )
            with ec2:
                new_fee = st.number_input("Total Fee Amount", min_value=0.0, step=100.0, value=float(rec["fee_amount"]) if pd.notna(rec["fee_amount"]) else 0.0, format="%f", key=f"edit_fee_{selected}")
                new_received = st.number_input("Amount Received", min_value=0.0, step=100.0, value=float(rec.get("amount_received", 0) or 0), format="%f", key=f"edit_received_{selected}")
                _n_inst = int(rec["num_installments"]) if pd.notna(rec["num_installments"]) else 1
                new_num_inst = st.selectbox("Number of Installments", options=[1,2,3,4,5], index=max(0, n_inst-1), key=f"edit_num_inst{selected}")

            # Installment fields
            ed_cols = st.columns(5)
            new_inst_dates = []
            new_inst_amounts = []
            new_inst_statuses = []
            
            for i in range(5):
                with ed_cols[i]:
                    if i < new_num_inst:
                        existing = rec.get(f"installment_date_{i+1}") if f"installment_date_{i+1}" in rec.index else None
                        existing = existing if existing else rec.get("installment_date") if i == 0 else None
                        ts = pd.to_datetime(existing, errors="coerce") if existing and pd.notna(existing) else None
                        default_date = ts.date() if (ts is not None and pd.notna(ts)) else datetime.utcnow().date()
                        
                        new_inst_dates.append(st.date_input(f"Inst {i+1} Date", value=default_date, key=f"edit_date_{selected}_{i+1}"))
                        existing_amt = rec.get(f"installment_amount_{i+1}") if f"installment_amount_{i+1}" in rec.index else 0
                        new_inst_amounts.append(st.number_input(f"Inst {i+1} Amt", min_value=0.0, step=100.0, value=float(existing_amt or 0), format="%f", key=f"edit_amt_{selected}_{i+1}"))
                        existing_status = rec.get(f"installment_status_{i+1}") if f"installment_status_{i+1}" in rec.index else "Pending"
                        new_inst_statuses.append(st.selectbox(f"Inst {i+1} Status", options=["Paid","Pending","Overdue"], index=["Paid","Pending","Overdue"].index(existing_status) if existing_status in ["Paid","Pending","Overdue"] else 1, key=f"edit_status_{selected}_{i+1}"))
                    else:
                        new_inst_dates.append(None)
                        new_inst_amounts.append(0.0)
                        new_inst_statuses.append("Pending")

            col_btn1, col_btn2 = st.columns([1,1])
            with col_btn1:
                if st.button("Save Changes", type="primary", key=f"save_changes_{selected}"):
                    auto_recv = float(sum(new_inst_amounts[i] for i in range(new_num_inst) if new_inst_statuses[i] == "Paid"))
                    ok = update_record(
                        selected,
                        {
                            "student_email": new_student_email.strip().lower(),
                            "student_name": new_student_name.strip(),
                            "phone_number": new_phone.strip(),
                            "course": new_course,
                            "fee_amount": float(new_fee),
                            "amount_received": float(max(new_received, auto_recv)),
                            "num_installments": int(new_num_inst),
                            "installment_date": datetime.combine(new_inst_dates[0] or datetime.utcnow().date(), datetime.min.time()).isoformat() if new_num_inst >= 1 else "",
                            **{f"installment_date_{i+1}": (datetime.combine(new_inst_dates[i], datetime.min.time()).isoformat() if new_inst_dates[i] else "") for i in range(5)},
                            **{f"installment_amount_{i+1}": float(new_inst_amounts[i]) for i in range(5)},
                            **{f"installment_status_{i+1}": new_inst_statuses[i] for i in range(5)},
                        },
                    )
                    if ok:
                        st.success("Record updated")
                        # Reset reminder dismissal
                        if "reminders_dismissed" in st.session_state:
                            st.session_state.reminders_dismissed = False
                        st.rerun()
                    else:
                        st.error("Failed to update")
            
            with col_btn2:
                confirm_del = st.checkbox("Confirm delete", key=f"confirm_del_{selected}")
                if st.button("Delete Record", type="secondary", disabled=not confirm_del, key=f"delete_{selected}"):
                    if delete_record(selected):
                        st.success("Record deleted")
                        # Reset reminder dismissal
                        if "reminders_dismissed" in st.session_state:
                            st.session_state.reminders_dismissed = False
                        st.rerun()
                    else:
                        st.error("Failed to delete")


def main():
    sidebar_login()

    st.title("Student Fees Management")
    st.caption("Users can add and view their own student fee records.")

    if not is_authenticated():
        st.info("Please log in from the sidebar to continue.")
        return

    # Check for installment reminders and play sound notification
    check_installment_reminders()

    # Summary Toolbar
    summary_toolbar()
    st.markdown("---")
    add_record_form()
    st.markdown("---")
    my_records_view()


if __name__ == "__main__":
    main()