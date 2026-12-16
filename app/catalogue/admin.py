from decimal import Decimal

from django import forms
from django.contrib import admin
from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import formats

from .models import Composition, EntreeStock, LigneComposition, Production, Produit, Unite


class ProduitAdminForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ["nom", "type", "description", "image", "unite", "prix", "marge", "bio", "actif"]

    def clean_unite(self):
        unite = self.cleaned_data["unite"]
        if self.instance.pk and self.instance.unite_id != unite.pk:
            if self.instance.entrees_stock.exists() or self.instance.lignes_composition.exists():
                raise forms.ValidationError(
                    "L'unité ne peut pas être modifiée : ce produit a des entrées de stock "
                    "ou figure dans une composition."
                )
        return unite

    def clean_type(self):
        type_produit = self.cleaned_data["type"]
        if self.instance.pk and self.instance.type != type_produit:
            if (
                self.instance.compositions_panier.exists()
                or self.instance.lignes_composition.exists()
            ):
                raise forms.ValidationError(
                    "Le type ne peut pas être modifié : ce produit figure dans une composition."
                )
        return type_produit


@admin.register(Unite)
class UniteAdmin(admin.ModelAdmin):
    list_display = ["libelle"]
    search_fields = ["libelle"]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    form = ProduitAdminForm
    list_display = ["nom", "type", "unite", "total_recu", "prix", "marge", "bio", "actif"]
    list_filter = ["type", "unite", "bio", "actif"]
    search_fields = ["nom"]
    # Charge les unités avec les produits pour éviter une requête par ligne.
    list_select_related = ["unite"]

    def get_queryset(self, request):
        # Le total est calculé dans la même requête pour tous les produits affichés.
        produits = super().get_queryset(request)
        return produits.annotate(
            total_entrees=Coalesce(
                Sum("entrees_stock__quantite"),
                Value(Decimal("0.000")),
                output_field=DecimalField(max_digits=16, decimal_places=3),
            )
        )

    @admin.display(description="Total des entrées", ordering="total_entrees")
    def total_recu(self, produit):
        return produit.total_entrees


@admin.register(EntreeStock)
class EntreeStockAdmin(admin.ModelAdmin):
    list_display = ["date", "produit", "quantite", "unite", "origine"]
    list_filter = ["origine", "date"]
    search_fields = ["produit__nom"]
    list_select_related = ["produit__unite"]

    @admin.display(description="Unité")
    def unite(self, entree):
        return entree.produit.unite


@admin.register(Production)
class ProductionAdmin(admin.ModelAdmin):
    list_display = ["date_livraison", "mot_du_panier"]
    ordering = ["-date_livraison"]


class LigneCompositionInline(admin.TabularInline):
    model = LigneComposition
    extra = 1
    autocomplete_fields = ["produit"]
    fields = ["produit", "quantite", "unite", "mis_en_avant"]
    readonly_fields = ["unite"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("produit__unite")

    @admin.display(description="Unité")
    def unite(self, ligne):
        if not ligne.produit_id:
            return "-"
        return ligne.produit.unite.libelle


@admin.register(Composition)
class CompositionAdmin(admin.ModelAdmin):
    list_display = ["production", "panier"]
    list_select_related = ["production", "panier"]
    search_fields = ["panier__nom"]
    date_hierarchy = "production__date_livraison"
    inlines = [LigneCompositionInline]
    readonly_fields = ["estimation"]

    @admin.display(description="Valeur indicative des produits enregistrés")
    def estimation(self, composition):
        if not composition:
            return "Enregistrer la composition et ses produits pour voir une estimation."

        valeur = composition.valeur_indicative()
        if valeur is None:
            return "Aucun produit enregistré."

        montant = formats.number_format(valeur, decimal_pos=2, use_l10n=True)
        return f"{montant} € (prix actuels du catalogue)"
