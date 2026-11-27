"""Login email policy tests without a database connection."""
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from api.routers.mahasiswa import LoginProfile, login_profile


class AuthPolicyTest(unittest.TestCase):
    def login(self, email):
        return login_profile(LoginProfile(id="user", nama="User", email=email))

    def test_restricted_by_default_and_when_enabled(self):
        for setting in [None, "true", "", "invalid"]:
            with self.subTest(setting=setting), patch.dict(os.environ), patch(
                "api.routers.mahasiswa.execute_returning_one", return_value={}
            ) as save:
                os.environ.pop("REQUIRE_UNSRAT_EMAIL", None)
                if setting is not None:
                    os.environ["REQUIRE_UNSRAT_EMAIL"] = setting
                with self.assertRaises(HTTPException) as caught:
                    self.login("user@gmail.com")
                self.assertEqual(caught.exception.status_code, 403)
                save.assert_not_called()
                for email in ["user@unsrat.ac.id", "user@student.unsrat.ac.id"]:
                    self.login(email)
                with self.assertRaises(HTTPException):
                    self.login("user@fakeunsrat.ac.id")

    def test_public_mode_accepts_external_email_with_normal_role_rules(self):
        with patch.dict(os.environ, {"REQUIRE_UNSRAT_EMAIL": " False ",
                                     "ADMIN_EMAIL": "owner@gmail.com"}), patch(
            "api.routers.mahasiswa.execute_returning_one", return_value={}
        ) as save:
            self.login("user@gmail.com")
            self.assertEqual(save.call_args.args[1]["role"], "student")
            self.login("owner@gmail.com")
            self.assertEqual(save.call_args.args[1]["role"], "admin")
