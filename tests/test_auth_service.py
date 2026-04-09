import pytest
from unittest.mock import patch, MagicMock
from flask import Flask


# ── Test App Setup ─────────────────────────────────────────────────────────────

@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "test-secret-key"
    app.config["TESTING"] = True
    return app


@pytest.fixture
def app_ctx(app):
    with app.app_context():
        with app.test_request_context():
            yield app


# ── Helpers ────────────────────────────────────────────────────────────────────

def make_mock_conn(fetchone_result=None):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = fetchone_result
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_cursor
    return mock_conn


# ══════════════════════════════════════════════════════════════════════════════
# REGISTER
# ══════════════════════════════════════════════════════════════════════════════

class TestRegister:

    def test_register_success(self, app_ctx):
        """New username + new email → account created successfully."""
        mock_conn = make_mock_conn(fetchone_result=None)

        with patch("services.auth.get_db", return_value=mock_conn):
            from services.auth import register
            result = register("alice", "password123", "alice@example.com")

        assert result["success"] is True
        assert "success" in result["message"].lower() or "created" in result["message"].lower()

    def test_register_duplicate_username(self, app_ctx):
        """Existing username → returns failure with appropriate message."""
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"id": 1}
        mock_conn = MagicMock()
        mock_conn.execute.return_value = mock_cursor

        with patch("services.auth.get_db", return_value=mock_conn):
            from services.auth import register
            result = register("alice", "password123", "alice@example.com")

        assert result["success"] is False
        assert "username" in result["message"].lower()

    def test_register_duplicate_email(self, app_ctx):
        """Existing email → returns failure with appropriate message."""
        mock_cursor = MagicMock()
        mock_cursor.fetchone.side_effect = [None, {"id": 2}]
        mock_conn = MagicMock()
        mock_conn.execute.return_value = mock_cursor

        with patch("services.auth.get_db", return_value=mock_conn):
            from services.auth import register
            result = register("bob", "password123", "existing@example.com")

        assert result["success"] is False
        assert "email" in result["message"].lower()


# ══════════════════════════════════════════════════════════════════════════════
# LOGIN
# ══════════════════════════════════════════════════════════════════════════════

class TestLogin:

    def test_login_success(self, app_ctx):
        """Correct username + correct password → login successful."""
        from werkzeug.security import generate_password_hash
        from services.auth import login

        hashed = generate_password_hash("correctpassword")
        fake_user = {"id": 1, "username": "alice", "password": hashed}
        mock_conn = make_mock_conn(fetchone_result=fake_user)

        with patch("services.auth.get_db", return_value=mock_conn):
            result = login("alice", "correctpassword")

        assert result["success"] is True
        assert "login" in result["message"].lower() or "success" in result["message"].lower()

    def test_login_wrong_password(self, app_ctx):
        """Correct username but wrong password → failure."""
        from werkzeug.security import generate_password_hash
        from services.auth import login

        hashed = generate_password_hash("correctpassword")
        fake_user = {"id": 1, "username": "alice", "password": hashed}
        mock_conn = make_mock_conn(fetchone_result=fake_user)

        with patch("services.auth.get_db", return_value=mock_conn):
            result = login("alice", "wrongpassword")

        assert result["success"] is False
        assert "invalid" in result["message"].lower()

    def test_login_unknown_user(self, app_ctx):
        """Username does not exist → failure."""
        from services.auth import login

        mock_conn = make_mock_conn(fetchone_result=None)

        with patch("services.auth.get_db", return_value=mock_conn):
            result = login("nobody", "somepassword")

        assert result["success"] is False
        assert "invalid" in result["message"].lower()


# ══════════════════════════════════════════════════════════════════════════════
# LOGOUT
# ══════════════════════════════════════════════════════════════════════════════

class TestLogout:

    def test_logout_clears_session(self, app_ctx):
        """logout() clears the Flask session."""
        from flask import session
        from services.auth import logout

        session["user_id"] = 1
        session["username"] = "alice"

        logout()

        assert "user_id" not in session
        assert "username" not in session
