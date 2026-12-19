from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import (
    Composition,
    EntreeStock,
    LigneComposition,
    Production,
    Produit,
    TypeProduit,
    Unite,
)


class CompositionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser(
            username="admin_composition", password="mot-de-passe-de-test"
        )
        cls.kg = Unite.objects.create(libelle="kg")
        cls.piece = Unite.objects.create(libelle="pièce")
        cls.carotte = Produit.objects.create(nom="Carottes", unite=cls.kg, prix=Decimal("2.35"))
        cls.panier = Produit.objects.create(
            nom="Panier familial", type=TypeProduit.LOT, unite=cls.piece, prix=Decimal("15.00")
        )
        cls.production = Production.objects.create(date_livraison=date(2027, 1, 15))

    def setUp(self):
        self.client.force_login(self.admin)

    def donnees_composition(self, produit=None, quantite="1.250"):
        return {
            "production": self.production.pk,
            "panier": self.panier.pk,
            "lignes-TOTAL_FORMS": "1",
            "lignes-INITIAL_FORMS": "0",
            "lignes-MIN_NUM_FORMS": "0",
            "lignes-MAX_NUM_FORMS": "1000",
            "lignes-0-produit": produit or self.carotte.pk,
            "lignes-0-quantite": quantite,
            "lignes-0-mis_en_avant": "on",
        }

    def test_creation_depuis_l_administration(self):
        reponse = self.client.post(
            reverse("admin:catalogue_composition_add"), self.donnees_composition()
        )

        self.assertEqual(reponse.status_code, 302)
        ligne = LigneComposition.objects.get()
        self.assertEqual(ligne.produit, self.carotte)
        self.assertEqual(ligne.quantite, Decimal("1.250"))
        self.assertTrue(ligne.mis_en_avant)

    def test_l_unite_du_produit_est_affichee_dans_la_composition_enregistree(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        LigneComposition.objects.create(composition=composition, produit=self.carotte, quantite=1)

        reponse = self.client.get(
            reverse("admin:catalogue_composition_change", args=[composition.pk])
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "<p>kg</p>", html=True)

    def test_valeur_indicative_utilise_les_quantites_et_prix_actuels(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        autre_produit = Produit.objects.create(nom="Pommes", unite=self.kg, prix=Decimal("1.51"))
        LigneComposition.objects.create(
            composition=composition, produit=self.carotte, quantite=Decimal("1.235")
        )
        LigneComposition.objects.create(
            composition=composition, produit=autre_produit, quantite=Decimal("0.333")
        )

        with self.assertNumQueries(1):
            self.assertEqual(composition.valeur_indicative(), Decimal("3.41"))

        autre_produit.prix = Decimal("1.50")
        autre_produit.save(update_fields=["prix"])
        self.assertEqual(composition.valeur_indicative(), Decimal("3.40"))

    def test_valeur_indicative_arrondit_apres_addition_des_lignes(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        self.carotte.prix = Decimal("0.01")
        self.carotte.save(update_fields=["prix"])
        autre_produit = Produit.objects.create(nom="Pommes", unite=self.kg, prix=Decimal("0.01"))
        for produit in (self.carotte, autre_produit):
            LigneComposition.objects.create(
                composition=composition, produit=produit, quantite=Decimal("0.500")
            )

        self.assertEqual(composition.valeur_indicative(), Decimal("0.01"))

    def test_valeur_indicative_absente_sans_ligne(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        self.assertIsNone(composition.valeur_indicative())
        self.assertIsNone(Composition().valeur_indicative())

    def test_l_administration_affiche_la_valeur_indicative(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        LigneComposition.objects.create(composition=composition, produit=self.carotte, quantite=1)

        reponse = self.client.get(
            reverse("admin:catalogue_composition_change", args=[composition.pk])
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "2,35 € (prix actuels du catalogue)")

    def test_simulation_des_quantites_sans_modifier_le_stock(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        LigneComposition.objects.create(
            composition=composition, produit=self.carotte, quantite=Decimal("1.250")
        )
        salade = Produit.objects.create(nom="Salade", unite=self.piece, prix=Decimal("1.00"))
        LigneComposition.objects.create(
            composition=composition, produit=salade, quantite=Decimal("0.500")
        )
        entree = EntreeStock.objects.create(
            produit=self.carotte, quantite=Decimal("12.000"), origine=EntreeStock.Origine.RECOLTE
        )
        url = reverse("admin:catalogue_composition_simuler", args=[composition.pk])
        page_composition = self.client.get(
            reverse("admin:catalogue_composition_change", args=[composition.pk])
        )
        self.assertContains(page_composition, url)

        reponse = self.client.get(url, {"nombre_paniers": 4})

        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Carottes")
        self.assertContains(reponse, "5,000")
        self.assertContains(reponse, "kg")
        self.assertContains(reponse, "Salade")
        self.assertContains(reponse, "2,000")
        self.assertContains(reponse, "pièce")
        entree.refresh_from_db()
        self.assertEqual(entree.quantite, Decimal("12.000"))
        self.assertEqual(EntreeStock.objects.count(), 1)

    def test_la_simulation_refuse_un_nombre_de_paniers_invalide(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        url = reverse("admin:catalogue_composition_simuler", args=[composition.pk])
        for nombre in ("0", "-1", "1.5", "1000001"):
            with self.subTest(nombre=nombre):
                reponse = self.client.get(url, {"nombre_paniers": nombre})
                self.assertEqual(reponse.status_code, 200)
                self.assertIn("nombre_paniers", reponse.context["formulaire"].errors)
                self.assertIsNone(reponse.context["resultats"])

    def test_la_simulation_indique_une_composition_vide(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        url = reverse("admin:catalogue_composition_simuler", args=[composition.pk])

        reponse = self.client.get(url, {"nombre_paniers": 2})

        self.assertContains(reponse, "Cette composition ne contient aucun produit enregistré.")

    def test_la_simulation_exige_les_droits_sur_les_compositions(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        url = reverse("admin:catalogue_composition_simuler", args=[composition.pk])
        employe = get_user_model().objects.create_user(username="employe", is_staff=True)
        self.client.force_login(employe)

        reponse = self.client.get(url, {"nombre_paniers": 2})

        self.assertEqual(reponse.status_code, 403)

    def test_on_peut_retrouver_les_compositions_par_date_de_livraison(self):
        Composition.objects.create(production=self.production, panier=self.panier)
        autre_production = Production.objects.create(date_livraison=date(2026, 12, 15))
        autre_panier = Produit.objects.create(
            nom="Panier découverte", type=TypeProduit.LOT, unite=self.piece, prix=Decimal("8.00")
        )
        Composition.objects.create(production=autre_production, panier=autre_panier)

        reponse = self.client.get(
            reverse("admin:catalogue_composition_changelist"),
            {"production__date_livraison__year": 2027},
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, "Panier familial")
        self.assertNotContains(reponse, "Panier découverte")

    def test_l_administration_refuse_un_panier_comme_ingredient(self):
        reponse = self.client.post(
            reverse("admin:catalogue_composition_add"),
            self.donnees_composition(produit=self.panier.pk),
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Composition.objects.exists())
        self.assertContains(reponse, "Sélectionnez un choix valide")

    def test_l_administration_refuse_un_legume_comme_panier(self):
        donnees = self.donnees_composition()
        donnees["panier"] = self.carotte.pk
        reponse = self.client.post(reverse("admin:catalogue_composition_add"), donnees)

        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Composition.objects.exists())

    def test_l_administration_refuse_une_quantite_nulle(self):
        reponse = self.client.post(
            reverse("admin:catalogue_composition_add"), self.donnees_composition(quantite="0")
        )

        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Composition.objects.exists())

    def test_l_administration_refuse_deux_fois_le_meme_ingredient(self):
        donnees = self.donnees_composition()
        donnees.update(
            {
                "lignes-TOTAL_FORMS": "2",
                "lignes-1-produit": self.carotte.pk,
                "lignes-1-quantite": "2",
            }
        )
        reponse = self.client.post(reverse("admin:catalogue_composition_add"), donnees)

        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Composition.objects.exists())

    def test_la_base_refuse_une_quantite_nulle(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LigneComposition.objects.create(
                composition=composition, produit=self.carotte, quantite=0
            )

    def test_une_seule_composition_par_panier_et_livraison(self):
        Composition.objects.create(production=self.production, panier=self.panier)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Composition.objects.create(production=self.production, panier=self.panier)

    def test_un_produit_ne_peut_pas_figurer_deux_fois_dans_un_panier(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        LigneComposition.objects.create(composition=composition, produit=self.carotte, quantite=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LigneComposition.objects.create(
                composition=composition, produit=self.carotte, quantite=2
            )

    def test_produit_utilise_et_quantite_historique_proteges(self):
        composition = Composition.objects.create(production=self.production, panier=self.panier)
        LigneComposition.objects.create(composition=composition, produit=self.carotte, quantite=1)
        with self.assertRaises(ProtectedError):
            self.carotte.delete()

        donnees = {
            "nom": self.carotte.nom,
            "type": TypeProduit.VEGETAL,
            "unite": self.piece.pk,
            "prix": "2.35",
            "marge": "0",
            "actif": "on",
        }
        reponse = self.client.post(
            reverse("admin:catalogue_produit_change", args=[self.carotte.pk]), donnees
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertIn("unite", reponse.context["adminform"].form.errors)
        self.carotte.refresh_from_db()
        self.assertEqual(self.carotte.unite, self.kg)

        donnees["unite"] = self.kg.pk
        donnees["type"] = TypeProduit.NON_ALIMENTAIRE
        reponse = self.client.post(
            reverse("admin:catalogue_produit_change", args=[self.carotte.pk]), donnees
        )
        self.assertIn("type", reponse.context["adminform"].form.errors)
        self.carotte.refresh_from_db()
        self.assertEqual(self.carotte.type, TypeProduit.VEGETAL)
