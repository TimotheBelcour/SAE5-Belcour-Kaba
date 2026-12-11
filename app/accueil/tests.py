import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse


class PageAccueilTests(TestCase):
    def test_la_page_d_accueil_repond(self):
        reponse = self.client.get(reverse("accueil:index"))

        self.assertEqual(reponse.status_code, 200)
        self.assertTemplateUsed(reponse, "accueil/index.html")
        self.assertContains(reponse, "Jardins de Cocagne")
        self.assertContains(reponse, f'href="{reverse("admin:index")}"')
        self.assertContains(reponse, "entrées de stock")

    def test_la_page_d_administration_demande_une_connexion(self):
        reponse = self.client.get("/admin/")

        self.assertRedirects(reponse, "/admin/login/?next=/admin/")


class CompteAdministrateurTests(TestCase):
    """Le compte admin / sae5 imposé est créé à partir de variables d'environnement."""

    @mock.patch.dict(
        os.environ,
        {
            "DJANGO_SUPERUSER_USERNAME": "admin",
            "DJANGO_SUPERUSER_PASSWORD": "sae5",
            "DJANGO_SUPERUSER_EMAIL": "admin@example.com",
        },
    )
    def test_creation_du_compte_admin_sans_saisie(self):
        call_command("createsuperuser", interactive=False, verbosity=0)

        admin = get_user_model().objects.get(username="admin")
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("sae5"))
        self.assertTrue(self.client.login(username="admin", password="sae5"))


class CompteAdministrateurSecretTests(TestCase):
    def test_creation_du_compte_depuis_un_fichier_secret(self):
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "admin.txt"
            fichier.write_text("mot-de-passe-admin-test\n", encoding="utf-8")
            with mock.patch.dict(
                os.environ,
                {
                    "DJANGO_SUPERUSER_USERNAME": "admin-secret",
                    "DJANGO_SUPERUSER_EMAIL": "admin@example.com",
                    "DJANGO_SUPERUSER_PASSWORD": "",
                    "DJANGO_SUPERUSER_PASSWORD_FILE": str(fichier),
                },
            ):
                call_command("creer_admin", interactive=False, verbosity=0)
                self.assertEqual(os.environ["DJANGO_SUPERUSER_PASSWORD"], "")

        admin = get_user_model().objects.get(username="admin-secret")
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("mot-de-passe-admin-test"))

    @mock.patch.dict(
        os.environ,
        {"DJANGO_SUPERUSER_PASSWORD": "", "DJANGO_SUPERUSER_PASSWORD_FILE": ""},
    )
    def test_un_compte_sans_mot_de_passe_est_refuse(self):
        with self.assertRaisesMessage(CommandError, "est absent"):
            call_command("creer_admin", interactive=False, verbosity=0)

        self.assertFalse(get_user_model().objects.exists())

    @mock.patch.dict(
        os.environ,
        {
            "DJANGO_SUPERUSER_USERNAME": "admin-variable",
            "DJANGO_SUPERUSER_EMAIL": "admin@example.com",
            "DJANGO_SUPERUSER_PASSWORD": "mot-de-passe-variable-test",
            "DJANGO_SUPERUSER_PASSWORD_FILE": "",
        },
    )
    def test_la_variable_classique_reste_utilisable(self):
        call_command("creer_admin", interactive=False, verbosity=0)

        admin = get_user_model().objects.get(username="admin-variable")
        self.assertTrue(admin.check_password("mot-de-passe-variable-test"))
        self.assertEqual(os.environ["DJANGO_SUPERUSER_PASSWORD"], "mot-de-passe-variable-test")
