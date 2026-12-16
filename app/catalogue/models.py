from decimal import ROUND_HALF_UP, Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Unite(models.Model):
    libelle = models.CharField("libellé", max_length=50, unique=True)

    class Meta:
        ordering = ["libelle"]
        verbose_name = "unité"
        verbose_name_plural = "unités"

    def __str__(self):
        return self.libelle


class TypeProduit(models.TextChoices):
    VEGETAL = "vegetal", "Fruit ou légume"
    LOT = "lot", "Panier ou lot"
    AUTRE_ALIMENTAIRE = "autre_alimentaire", "Autre produit alimentaire"
    NON_ALIMENTAIRE = "non_alimentaire", "Produit non alimentaire"


class Produit(models.Model):
    nom = models.CharField("nom", max_length=150)
    type = models.CharField(
        "type de produit",
        max_length=20,
        choices=TypeProduit.choices,
        default=TypeProduit.VEGETAL,
    )
    description = models.TextField("description", blank=True)
    image = models.URLField("lien de l'image", max_length=500, blank=True)
    unite = models.ForeignKey(
        Unite,
        on_delete=models.PROTECT,
        related_name="produits",
        verbose_name="unité",
    )
    prix = models.DecimalField(
        "prix (€)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    marge = models.DecimalField(
        "marge (%)",
        max_digits=6,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        help_text="Pourcentage renseigné par le Jardin.",
    )
    bio = models.BooleanField("bio", default=False)
    actif = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "produit"
        verbose_name_plural = "produits"
        # Ces règles protègent aussi les imports qui ne passent pas par un formulaire.
        constraints = [
            models.CheckConstraint(
                condition=models.Q(prix__gte=0),
                name="catalogue_produit_prix_positif",
            ),
            models.CheckConstraint(
                condition=models.Q(marge__gte=0),
                name="catalogue_produit_marge_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(type__in=TypeProduit.values),
                name="catalogue_produit_type_valide",
            ),
        ]

    def __str__(self):
        return self.nom


class EntreeStock(models.Model):
    class Origine(models.TextChoices):
        RECOLTE = "recolte", "Récolte"
        ACHAT = "achat", "Achat"

    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="entrees_stock",
        verbose_name="produit",
    )
    date = models.DateField("date", default=timezone.localdate)
    quantite = models.DecimalField(
        "quantité",
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        help_text="Quantité exprimée dans l'unité du produit.",
    )
    origine = models.CharField("origine", max_length=10, choices=Origine.choices)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "entrée de stock"
        verbose_name_plural = "entrées de stock"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="catalogue_entree_quantite_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(origine__in=["recolte", "achat"]),
                name="catalogue_entree_origine_valide",
            ),
        ]

    def __str__(self):
        return f"{self.produit} : {self.quantite} {self.produit.unite}"


class Production(models.Model):
    date_livraison = models.DateField("date de livraison", unique=True)
    mot_du_panier = models.TextField("mot du panier", blank=True)

    class Meta:
        ordering = ["-date_livraison"]
        verbose_name = "production"
        verbose_name_plural = "productions"

    def __str__(self):
        return f"Livraison du {self.date_livraison:%d/%m/%Y}"


class Composition(models.Model):
    production = models.ForeignKey(
        Production, on_delete=models.CASCADE, related_name="compositions"
    )
    panier = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="compositions_panier",
        limit_choices_to={"type": TypeProduit.LOT},
        verbose_name="panier",
    )

    class Meta:
        ordering = ["-production__date_livraison", "panier__nom"]
        verbose_name = "composition de panier"
        verbose_name_plural = "compositions de paniers"
        constraints = [
            models.UniqueConstraint(
                fields=["production", "panier"], name="catalogue_composition_unique"
            )
        ]

    def __str__(self):
        return f"{self.panier} - {self.production}"

    def valeur_indicative(self):
        if not self.pk:
            return None

        lignes = self.lignes.select_related("produit")
        total = Decimal("0")
        nombre_lignes = 0
        for ligne in lignes:
            total += ligne.quantite * ligne.produit.prix
            nombre_lignes += 1

        if nombre_lignes == 0:
            return None
        # On arrondit le total, pas chaque ligne, pour garder la précision.
        return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class LigneComposition(models.Model):
    composition = models.ForeignKey(Composition, on_delete=models.CASCADE, related_name="lignes")
    produit = models.ForeignKey(
        Produit,
        on_delete=models.PROTECT,
        related_name="lignes_composition",
        limit_choices_to={"type": TypeProduit.VEGETAL},
        verbose_name="fruit ou légume",
    )
    quantite = models.DecimalField(
        "quantité par panier",
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        help_text="Quantité exprimée dans l'unité du produit.",
    )
    mis_en_avant = models.BooleanField("mis en avant", default=False)

    class Meta:
        ordering = ["produit__nom"]
        verbose_name = "produit du panier"
        verbose_name_plural = "produits du panier"
        constraints = [
            models.UniqueConstraint(
                fields=["composition", "produit"], name="catalogue_ligne_composition_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0), name="catalogue_ligne_quantite_positive"
            ),
        ]

    def __str__(self):
        return f"{self.produit} : {self.quantite} {self.produit.unite}"
