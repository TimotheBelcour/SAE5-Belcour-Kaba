import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from dotenv import dotenv_values

from .environnement import lire_secret
from .initialiser_secrets import FICHIERS_SECRETS, initialiser_secrets


class LectureSecretTests(SimpleTestCase):
    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = Path(dossier.name)
        self.fichier = self.dossier / "secret.txt"

    def test_une_variable_classique_reste_utilisable(self):
        with mock.patch.dict(os.environ, {"SECRET_TEST": "valeur-test", "SECRET_TEST_FILE": ""}):
            self.assertEqual(lire_secret("SECRET_TEST"), "valeur-test")

    def test_un_fichier_est_lu_sans_son_retour_a_la_ligne(self):
        self.fichier.write_text("valeur-test\n", encoding="utf-8")
        with mock.patch.dict(
            os.environ, {"SECRET_TEST": "", "SECRET_TEST_FILE": str(self.fichier)}
        ):
            self.assertEqual(lire_secret("SECRET_TEST"), "valeur-test")

    def test_un_chemin_relatif_part_de_la_racine_du_projet(self):
        self.fichier.write_text("valeur-test", encoding="utf-8")
        with (
            mock.patch("config.environnement.DOSSIER_PROJET", self.dossier),
            mock.patch.dict(os.environ, {"SECRET_TEST": "", "SECRET_TEST_FILE": "secret.txt"}),
        ):
            self.assertEqual(lire_secret("SECRET_TEST"), "valeur-test")

    def test_deux_sources_en_meme_temps_sont_refusees(self):
        with (
            mock.patch.dict(
                os.environ, {"SECRET_TEST": "valeur-test", "SECRET_TEST_FILE": str(self.fichier)}
            ),
            self.assertRaisesMessage(ImproperlyConfigured, "pas les deux"),
        ):
            lire_secret("SECRET_TEST")

    def test_un_fichier_absent_est_signale(self):
        with (
            mock.patch.dict(os.environ, {"SECRET_TEST": "", "SECRET_TEST_FILE": str(self.fichier)}),
            self.assertRaisesMessage(ImproperlyConfigured, "Impossible de lire"),
        ):
            lire_secret("SECRET_TEST")

    def test_un_fichier_vide_est_refuse(self):
        self.fichier.write_text(" \n", encoding="utf-8")
        with (
            mock.patch.dict(os.environ, {"SECRET_TEST": "", "SECRET_TEST_FILE": str(self.fichier)}),
            self.assertRaisesMessage(ImproperlyConfigured, "est vide"),
        ):
            lire_secret("SECRET_TEST")


class InitialisationSecretsTests(SimpleTestCase):
    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = Path(dossier.name)
        self.fichier_env = self.dossier / ".env"
        (self.dossier / ".env.example").write_text("HTTP_PORT=8000\n", encoding="utf-8")

    def test_une_nouvelle_configuration_cree_les_fichiers(self):
        initialiser_secrets(self.dossier)

        variables = dotenv_values(self.fichier_env)
        for nom, nom_fichier in FICHIERS_SECRETS.items():
            with self.subTest(secret=nom):
                fichier = self.dossier / "secrets" / nom_fichier
                self.assertGreater(len(fichier.read_text(encoding="utf-8").strip()), 40)
                self.assertNotIn(nom, variables)
                self.assertEqual(variables[f"{nom}_FILE"], f"secrets/{nom_fichier}")

    def test_la_migration_garde_les_anciennes_valeurs(self):
        self.fichier_env.write_text(
            "HTTP_PORT=8123\n"
            "DJANGO_SECRET_KEY='cle-test-avec-#-et-espaces conserves'\n"
            "POSTGRES_PASSWORD='ancien-mot-de-passe-test'\n"
            "DJANGO_SUPERUSER_PASSWORD='mot-de-passe-admin-test'\n",
            encoding="utf-8",
        )
        anciennes_variables = dotenv_values(self.fichier_env)

        initialiser_secrets(self.dossier)

        nouvelles_variables = dotenv_values(self.fichier_env)
        self.assertEqual(nouvelles_variables["HTTP_PORT"], "8123")
        for nom, nom_fichier in FICHIERS_SECRETS.items():
            with self.subTest(secret=nom):
                fichier = self.dossier / "secrets" / nom_fichier
                self.assertEqual(
                    fichier.read_text(encoding="utf-8").strip(), anciennes_variables[nom]
                )
                self.assertNotIn(nom, nouvelles_variables)

    def test_un_second_lancement_ne_change_pas_les_secrets(self):
        initialiser_secrets(self.dossier)
        valeurs = {
            nom: (self.dossier / "secrets" / nom).read_text(encoding="utf-8")
            for nom in FICHIERS_SECRETS.values()
        }

        initialiser_secrets(self.dossier)

        for nom, valeur in valeurs.items():
            self.assertEqual((self.dossier / "secrets" / nom).read_text(encoding="utf-8"), valeur)

    def test_un_conflit_ne_remplace_pas_un_secret_existant(self):
        dossier_secrets = self.dossier / "secrets"
        dossier_secrets.mkdir()
        fichier = dossier_secrets / "django_secret_key.txt"
        fichier.write_text("valeur-existante-test\n", encoding="utf-8")
        self.fichier_env.write_text("DJANGO_SECRET_KEY=autre-valeur-test\n", encoding="utf-8")

        with self.assertRaisesMessage(ValueError, "diffère de .env"):
            initialiser_secrets(self.dossier)

        self.assertEqual(fichier.read_text(encoding="utf-8"), "valeur-existante-test\n")
        self.assertEqual(dotenv_values(self.fichier_env)["DJANGO_SECRET_KEY"], "autre-valeur-test")

    def test_un_fichier_existant_vide_est_signale(self):
        dossier_secrets = self.dossier / "secrets"
        dossier_secrets.mkdir()
        (dossier_secrets / "django_secret_key.txt").write_text("", encoding="utf-8")

        with self.assertRaisesMessage(ValueError, "est vide"):
            initialiser_secrets(self.dossier)
