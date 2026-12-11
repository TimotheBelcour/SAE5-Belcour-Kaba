from django.contrib import admin

from .models import Produit, Unite


@admin.register(Unite)
class UniteAdmin(admin.ModelAdmin):
    list_display = ["libelle"]
    search_fields = ["libelle"]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ["nom", "type", "unite", "prix", "marge", "bio", "actif"]
    list_filter = ["type", "unite", "bio", "actif"]
    search_fields = ["nom"]
    # Charge les unités avec les produits pour éviter une requête par ligne.
    list_select_related = ["unite"]
