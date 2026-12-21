"""Connaissances de l'Analyste au-delà des cinq domaines du classificateur NLP.

- CATALOG : sujets supplémentaires reconnus par leur vocabulaire (voitures, films, réservations…),
  chacun avec ses champs typés, la conception de son site et des données de démonstration.
- parse_fields() : champs décrits librement dans la demande (« … avec marque, modèle, année et prix »).
- Mini-jeux : une demande de jeu produit une salle d'arcade (quatre mini-jeux originaux + classement).
- analyse_scope() : ce que le système ne sait pas faire, pour le dire au lieu de livrer un projet hors sujet.
"""
from __future__ import annotations

import re
import unicodedata

from .models import DOMAIN_SYNONYMS, GENERIC_WORDS, MANAGE_WORDS, evaluation_summary, request_evaluation


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _f(name, type_="str", required=False, **extra):
    return {"name": name, "type": type_, "required": required, **extra}


# ---------------------------------------------------------------------------
# Catalogue de sujets
# ---------------------------------------------------------------------------
# « words » : vocabulaire (sans accent) qui désigne le sujet ; « site » suit le format de website.KINDS,
# avec en plus icon / eyebrow / section / visual pour personnaliser l'affichage.
CATALOG: dict[str, dict] = {
    "voiture": {
        "plural": "voitures", "label": ("voiture", "voitures"), "feminine": True,
        "words": "voiture voitures vehicule vehicules automobile automobiles auto autos concession concessionnaire "
                 "garage parc_automobile car cars",
        "fields": [
            _f("marque", required=True), _f("modele", required=True),
            _f("annee", "int", True, min=1950, max=2100), _f("kilometrage", "int", min=0, max=2_000_000),
            _f("carburant", choices=["Essence", "Diesel", "Hybride", "Électrique"]),
            _f("prix_centimes", "int", min=0, max=100_000_000),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "car", "title": "Parc automobile",
            "eyebrow": "Véhicules d'occasion", "section": "Véhicules disponibles",
            "tagline": "Comparez les véhicules par marque, carburant, kilométrage et prix.",
            "title_fields": ["marque", "modele"], "subtitle": "carburant", "badge": "annee", "meta": ["kilometrage"],
            "search": ["marque", "modele"], "filters": ["carburant", "marque"],
            "sort": ["prix_asc", "prix_desc", "annee_desc", "kilometrage_asc"],
        },
        "rows": [
            {"marque": "Renault", "modele": "Clio V", "annee": 2021, "kilometrage": 38_000, "carburant": "Essence", "prix_centimes": 1_390_000},
            {"marque": "Peugeot", "modele": "208", "annee": 2022, "kilometrage": 21_500, "carburant": "Essence", "prix_centimes": 1_650_000},
            {"marque": "Dacia", "modele": "Duster", "annee": 2019, "kilometrage": 84_000, "carburant": "Diesel", "prix_centimes": 1_290_000},
            {"marque": "Toyota", "modele": "Yaris Hybride", "annee": 2023, "kilometrage": 12_000, "carburant": "Hybride", "prix_centimes": 2_150_000},
            {"marque": "Renault", "modele": "Zoé", "annee": 2020, "kilometrage": 46_000, "carburant": "Électrique", "prix_centimes": 1_480_000},
            {"marque": "Citroën", "modele": "C3", "annee": 2018, "kilometrage": 97_000, "carburant": "Diesel", "prix_centimes": 890_000},
            {"marque": "Fiat", "modele": "500", "annee": 2021, "kilometrage": 29_000, "carburant": "Hybride", "prix_centimes": 1_240_000},
        ],
    },
    "client": {
        "plural": "clients", "label": ("client", "clients"),
        "words": "client clients cliente clientele crm prospect prospects carnet_d_adresses customer customers",
        "fields": [
            _f("nom", required=True), _f("prenom", required=True), _f("email", "email", True),
            _f("telephone"), _f("entreprise"), _f("ville"),
        ],
        "site": {
            "kind": "annuaire", "layout": "grid", "icon": "users", "title": "Fichier clients",
            "eyebrow": "Relation client", "section": "Les clients",
            "tagline": "Retrouvez un client par nom, entreprise ou ville.",
            "title_fields": ["prenom", "nom"], "subtitle": "entreprise", "badge": "ville", "meta": ["email", "telephone"],
            "search": ["nom", "prenom", "entreprise", "ville"], "filters": ["ville"], "sort": ["nom", "entreprise", "ville"],
        },
        "rows": [
            {"nom": "Lambert", "prenom": "Julie", "email": "julie.lambert@atelier-nord.example", "telephone": "01 23 45 67 01", "entreprise": "Atelier Nord", "ville": "Lille"},
            {"nom": "El Idrissi", "prenom": "Karim", "email": "karim.elidrissi@medina-tech.example", "telephone": "05 22 45 67 02", "entreprise": "Médina Tech", "ville": "Casablanca"},
            {"nom": "Roux", "prenom": "Antoine", "email": "antoine.roux@boulangerie-roux.example", "telephone": "04 23 45 67 03", "entreprise": "Boulangerie Roux", "ville": "Lyon"},
            {"nom": "Nguyen", "prenom": "Linh", "email": "linh.nguyen@studio-lotus.example", "telephone": "01 23 45 67 04", "entreprise": "Studio Lotus", "ville": "Paris"},
            {"nom": "Bennani", "prenom": "Salma", "email": "salma.bennani@atlas-conseil.example", "telephone": "05 37 45 67 05", "entreprise": "Atlas Conseil", "ville": "Rabat"},
            {"nom": "Garcia", "prenom": "Hugo", "email": "hugo.garcia@velo-sud.example", "telephone": "05 23 45 67 06", "entreprise": "Vélo Sud", "ville": "Toulouse"},
        ],
    },
    "film": {
        "plural": "films", "label": ("film", "films"),
        "words": "film films cinema cinematheque videotheque filmotheque movie movies serie series",
        "fields": [
            _f("titre", required=True), _f("realisateur", required=True),
            _f("annee", "int", True, min=1888, max=2100),
            _f("genre", choices=["Drame", "Comédie", "Science-fiction", "Animation", "Aventure", "Policier"]),
            _f("duree_min", "int", min=1, max=900), _f("note", "int", min=0, max=10),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "film", "visual": "cover", "title": "Cinémathèque",
            "eyebrow": "Collection de films", "section": "Tous les films",
            "tagline": "Parcourez la collection par titre, réalisateur, genre ou année.",
            "title_fields": ["titre"], "subtitle": "realisateur", "badge": "annee", "meta": ["genre", "duree_min", "note"],
            "search": ["titre", "realisateur"], "filters": ["genre"], "sort": ["titre", "annee_desc", "annee_asc", "note_desc"],
        },
        "rows": [
            {"titre": "Le Voyage dans la Lune", "realisateur": "Georges Méliès", "annee": 1902, "genre": "Science-fiction", "duree_min": 14, "note": 8},
            {"titre": "Les Quatre Cents Coups", "realisateur": "François Truffaut", "annee": 1959, "genre": "Drame", "duree_min": 99, "note": 8},
            {"titre": "Playtime", "realisateur": "Jacques Tati", "annee": 1967, "genre": "Comédie", "duree_min": 124, "note": 8},
            {"titre": "Le Roi et l'Oiseau", "realisateur": "Paul Grimault", "annee": 1980, "genre": "Animation", "duree_min": 87, "note": 8},
            {"titre": "Le Cercle rouge", "realisateur": "Jean-Pierre Melville", "annee": 1970, "genre": "Policier", "duree_min": 140, "note": 8},
            {"titre": "La Belle et la Bête", "realisateur": "Jean Cocteau", "annee": 1946, "genre": "Aventure", "duree_min": 93, "note": 8},
            {"titre": "Cléo de 5 à 7", "realisateur": "Agnès Varda", "annee": 1962, "genre": "Drame", "duree_min": 90, "note": 8},
        ],
    },
    "recette": {
        "plural": "recettes", "label": ("recette", "recettes"), "feminine": True,
        "words": "recette recettes cuisine cuisiner gastronomie recipe recipes",
        "fields": [
            _f("nom", required=True), _f("categorie", required=True, choices=["Entrée", "Plat", "Dessert", "Boisson"]),
            _f("temps_min", "int", True, min=1, max=1440),
            _f("difficulte", choices=["Facile", "Moyenne", "Difficile"]), _f("portions", "int", min=1, max=50),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "utensils", "title": "Carnet de recettes",
            "eyebrow": "Cuisine maison", "section": "Toutes les recettes",
            "tagline": "Trouvez une recette selon la catégorie, le temps disponible et la difficulté.",
            "title_fields": ["nom"], "badge": "categorie", "meta": ["temps_min", "difficulte", "portions"],
            "search": ["nom"], "filters": ["categorie", "difficulte"], "sort": ["nom", "temps_min_asc"], "create": True,
        },
        "rows": [
            {"nom": "Soupe à l'oignon", "categorie": "Entrée", "temps_min": 50, "difficulte": "Facile", "portions": 4},
            {"nom": "Tajine de poulet aux citrons confits", "categorie": "Plat", "temps_min": 90, "difficulte": "Moyenne", "portions": 6},
            {"nom": "Ratatouille", "categorie": "Plat", "temps_min": 75, "difficulte": "Facile", "portions": 4},
            {"nom": "Tarte Tatin", "categorie": "Dessert", "temps_min": 60, "difficulte": "Moyenne", "portions": 8},
            {"nom": "Thé à la menthe", "categorie": "Boisson", "temps_min": 10, "difficulte": "Facile", "portions": 4},
            {"nom": "Soufflé au fromage", "categorie": "Entrée", "temps_min": 45, "difficulte": "Difficile", "portions": 4},
            {"nom": "Crème brûlée", "categorie": "Dessert", "temps_min": 55, "difficulte": "Moyenne", "portions": 6},
        ],
    },
    "evenement": {
        "plural": "evenements", "label": ("événement", "événements"),
        "words": "evenement evenements evenementiel conference conferences concert concerts festival festivals "
                 "spectacle spectacles event events",
        "fields": [
            _f("titre", required=True), _f("lieu", required=True), _f("date", "date", True),
            _f("categorie", choices=["Conférence", "Atelier", "Concert", "Sport"]),
            _f("places", "int", min=0, max=100_000), _f("prix_centimes", "int", min=0, max=1_000_000),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "calendar", "title": "Agenda des événements",
            "eyebrow": "À venir", "section": "Programme",
            "tagline": "Consultez les prochains événements par date, lieu ou catégorie.",
            "title_fields": ["titre"], "subtitle": "lieu", "badge": "date", "meta": ["categorie", "places"],
            "search": ["titre", "lieu"], "filters": ["categorie"], "sort": ["date_asc", "date_desc", "titre", "prix_asc"],
        },
        "rows": [
            {"titre": "Journée de l'intelligence artificielle", "lieu": "Amphithéâtre A", "date": "2027-02-11", "categorie": "Conférence", "places": 220, "prix_centimes": 0},
            {"titre": "Atelier Docker pour débutants", "lieu": "Salle 204", "date": "2027-02-18", "categorie": "Atelier", "places": 24, "prix_centimes": 1500},
            {"titre": "Concert de printemps", "lieu": "Auditorium", "date": "2027-03-21", "categorie": "Concert", "places": 350, "prix_centimes": 1200},
            {"titre": "Tournoi de futsal inter-filières", "lieu": "Gymnase", "date": "2027-03-06", "categorie": "Sport", "places": 80, "prix_centimes": 500},
            {"titre": "Soutenances des projets de fin de module", "lieu": "Salle des actes", "date": "2027-01-28", "categorie": "Conférence", "places": 60, "prix_centimes": 0},
            {"titre": "Atelier sécurité web (OWASP)", "lieu": "Salle 112", "date": "2027-04-08", "categorie": "Atelier", "places": 30, "prix_centimes": 1000},
        ],
    },
    "reservation": {
        "plural": "reservations", "label": ("réservation", "réservations"), "feminine": True,
        "words": "reservation reservations reserver rendez_vous rdv booking bookings",
        "fields": [
            _f("nom", required=True), _f("email", "email", True), _f("date", "date", True),
            _f("heure", required=True), _f("personnes", "int", True, min=1, max=50),
            _f("statut", required=True, choices=["En attente", "Confirmée", "Terminée"]),
        ],
        "site": {
            "kind": "kanban", "layout": "board", "icon": "calendar", "title": "Réservations",
            "eyebrow": "Planning", "section": "Suivi des réservations",
            "tagline": "Enregistrez une demande, puis suivez-la de « En attente » à « Terminée ».",
            "title_fields": ["nom"], "subtitle": "heure", "badge": "date", "group": "statut",
            "search": ["nom"], "sort": ["date_asc", "nom"], "private": ["email"], "create": True,
        },
        "rows": [
            {"nom": "Famille Morel", "email": "morel@exemple.org", "date": "2027-01-15", "heure": "19:30", "personnes": 4, "statut": "Confirmée"},
            {"nom": "Yasmine Tazi", "email": "yasmine.tazi@exemple.org", "date": "2027-01-15", "heure": "20:00", "personnes": 2, "statut": "En attente"},
            {"nom": "Paul Girard", "email": "paul.girard@exemple.org", "date": "2027-01-16", "heure": "12:30", "personnes": 6, "statut": "En attente"},
            {"nom": "Équipe marketing", "email": "marketing@exemple.org", "date": "2027-01-12", "heure": "13:00", "personnes": 9, "statut": "Terminée"},
            {"nom": "Omar Alaoui", "email": "omar.alaoui@exemple.org", "date": "2027-01-17", "heure": "20:30", "personnes": 3, "statut": "Confirmée"},
            {"nom": "Lucie Bernard", "email": "lucie.bernard@exemple.org", "date": "2027-01-10", "heure": "19:00", "personnes": 2, "statut": "Terminée"},
        ],
    },
    "cours": {
        "plural": "cours", "label": ("cours", "cours"),
        "words": "cours formation formations tutoriel tutoriels mooc e_learning elearning course courses",
        "fields": [
            _f("titre", required=True), _f("formateur", required=True),
            _f("niveau", required=True, choices=["Débutant", "Intermédiaire", "Avancé"]),
            _f("duree_heures", "int", min=1, max=1000), _f("prix_centimes", "int", min=0, max=1_000_000),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "cap", "title": "Catalogue de formations",
            "eyebrow": "Formation continue", "section": "Toutes les formations",
            "tagline": "Choisissez une formation selon votre niveau, sa durée et son prix.",
            "title_fields": ["titre"], "subtitle": "formateur", "badge": "niveau", "meta": ["duree_heures"],
            "search": ["titre", "formateur"], "filters": ["niveau"], "sort": ["titre", "prix_asc", "duree_heures_asc"],
        },
        "rows": [
            {"titre": "Python pour l'analyse de données", "formateur": "Nadia Amrani", "niveau": "Débutant", "duree_heures": 21, "prix_centimes": 39_000},
            {"titre": "Apprentissage automatique : les bases", "formateur": "Yassine Benali", "niveau": "Intermédiaire", "duree_heures": 35, "prix_centimes": 69_000},
            {"titre": "Déployer avec Docker", "formateur": "Claire Martin", "niveau": "Intermédiaire", "duree_heures": 14, "prix_centimes": 45_000},
            {"titre": "Sécurité des applications web", "formateur": "Thomas Leroy", "niveau": "Avancé", "duree_heures": 28, "prix_centimes": 79_000},
            {"titre": "SQL de A à Z", "formateur": "Sophie Dubois", "niveau": "Débutant", "duree_heures": 18, "prix_centimes": 29_000},
            {"titre": "Systèmes multi-agents", "formateur": "Inès Moreau", "niveau": "Avancé", "duree_heures": 24, "prix_centimes": 89_000},
        ],
    },
    "facture": {
        "plural": "factures", "label": ("facture", "factures"), "feminine": True,
        "words": "facture factures facturation devis invoice invoices",
        "fields": [
            _f("numero", required=True), _f("client", required=True), _f("date", "date", True),
            _f("montant_centimes", "int", True, min=0, max=1_000_000_000),
            _f("statut", required=True, choices=["En attente", "Payée", "En retard"]),
        ],
        "site": {
            "kind": "registre", "layout": "table", "icon": "receipt", "title": "Suivi des factures",
            "eyebrow": "Facturation", "section": "Toutes les factures", "price_stat": "sum",
            "tagline": "Suivez les factures émises, leur montant et leur état de paiement.",
            "title_fields": ["numero"], "columns": ["client", "date", "montant_centimes", "statut"],
            "search": ["numero", "client"], "filters": ["statut"], "sort": ["date_desc", "montant_centimes_desc", "client"],
        },
        "rows": [
            {"numero": "F-2026-041", "client": "Atelier Nord", "date": "2026-11-04", "montant_centimes": 184_000, "statut": "Payée"},
            {"numero": "F-2026-042", "client": "Médina Tech", "date": "2026-11-12", "montant_centimes": 560_000, "statut": "Payée"},
            {"numero": "F-2026-043", "client": "Studio Lotus", "date": "2026-11-20", "montant_centimes": 92_500, "statut": "En retard"},
            {"numero": "F-2026-044", "client": "Atlas Conseil", "date": "2026-12-02", "montant_centimes": 310_000, "statut": "En attente"},
            {"numero": "F-2026-045", "client": "Vélo Sud", "date": "2026-12-09", "montant_centimes": 47_900, "statut": "En attente"},
            {"numero": "F-2026-046", "client": "Boulangerie Roux", "date": "2026-12-15", "montant_centimes": 128_000, "statut": "Payée"},
        ],
    },
    "bien": {
        "plural": "biens", "label": ("bien", "biens"),
        "words": "immobilier immobiliere immobiliers appartement appartements maison maisons logement logements "
                 "villa villas real_estate",
        "fields": [
            _f("titre", required=True), _f("ville", required=True),
            _f("type_bien", required=True, choices=["Appartement", "Maison", "Studio", "Terrain"]),
            _f("surface_m2", "int", True, min=1, max=100_000), _f("pieces", "int", min=0, max=50),
            _f("prix_centimes", "int", True, min=0, max=10_000_000_000),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "home", "title": "Agence immobilière",
            "eyebrow": "Biens à vendre", "section": "Les annonces",
            "tagline": "Filtrez les biens par ville et par type, puis comparez surfaces et prix.",
            "title_fields": ["titre"], "subtitle": "ville", "badge": "type_bien", "meta": ["surface_m2", "pieces"],
            "search": ["titre", "ville"], "filters": ["type_bien", "ville"], "sort": ["prix_asc", "prix_desc", "surface_m2_desc"],
        },
        "rows": [
            {"titre": "Appartement lumineux avec balcon", "ville": "Casablanca", "type_bien": "Appartement", "surface_m2": 86, "pieces": 3, "prix_centimes": 13_500_000},
            {"titre": "Maison de ville avec jardin", "ville": "Rabat", "type_bien": "Maison", "surface_m2": 142, "pieces": 5, "prix_centimes": 28_900_000},
            {"titre": "Studio proche université", "ville": "Lyon", "type_bien": "Studio", "surface_m2": 24, "pieces": 1, "prix_centimes": 9_800_000},
            {"titre": "Terrain constructible", "ville": "Marrakech", "type_bien": "Terrain", "surface_m2": 600, "pieces": 0, "prix_centimes": 7_200_000},
            {"titre": "Trois-pièces rénové", "ville": "Paris", "type_bien": "Appartement", "surface_m2": 61, "pieces": 3, "prix_centimes": 54_000_000},
            {"titre": "Maison familiale", "ville": "Toulouse", "type_bien": "Maison", "surface_m2": 118, "pieces": 5, "prix_centimes": 31_500_000},
        ],
    },
    "animal": {
        "plural": "animaux", "label": ("animal", "animaux"),
        "words": "animal animaux refuge veterinaire animalerie chien chiens chat chats adoption pet pets",
        "fields": [
            _f("nom", required=True), _f("espece", required=True, choices=["Chien", "Chat", "Lapin", "Oiseau", "Autre"]),
            _f("race"), _f("age", "int", min=0, max=40), _f("adopte", required=True, choices=["Non", "Oui"]),
        ],
        "site": {
            "kind": "annuaire", "layout": "grid", "icon": "paw", "title": "Refuge animalier",
            "eyebrow": "Adoption", "section": "Nos pensionnaires",
            "tagline": "Rencontrez les animaux du refuge et trouvez votre futur compagnon.",
            "title_fields": ["nom"], "subtitle": "race", "badge": "espece", "meta": ["age", "adopte"],
            "search": ["nom", "race"], "filters": ["espece", "adopte"], "sort": ["nom", "age_asc"],
        },
        "rows": [
            {"nom": "Biscotte", "espece": "Chien", "race": "Berger croisé", "age": 3, "adopte": "Non"},
            {"nom": "Moka", "espece": "Chat", "race": "Européen", "age": 2, "adopte": "Non"},
            {"nom": "Pistache", "espece": "Lapin", "race": "Bélier nain", "age": 1, "adopte": "Oui"},
            {"nom": "Olive", "espece": "Chat", "race": "Chartreux", "age": 5, "adopte": "Non"},
            {"nom": "Rio", "espece": "Oiseau", "race": "Perruche", "age": 2, "adopte": "Oui"},
            {"nom": "Tango", "espece": "Chien", "race": "Épagneul", "age": 7, "adopte": "Non"},
        ],
    },
    "materiel": {
        "plural": "materiels", "label": ("matériel", "matériel"),
        "words": "materiel materiels equipement equipements outillage parc_informatique ordinateur ordinateurs "
                 "appareil appareils equipment",
        "fields": [
            _f("nom", required=True), _f("categorie", required=True), _f("quantite", "int", True, min=0, max=100_000),
            _f("emplacement"), _f("etat", required=True, choices=["Neuf", "Bon", "À réparer", "Hors service"]),
        ],
        "site": {
            "kind": "registre", "layout": "table", "icon": "box", "title": "Inventaire du matériel",
            "eyebrow": "Parc matériel", "section": "Tout le matériel",
            "tagline": "Localisez le matériel, vérifiez les quantités et repérez ce qui doit être réparé.",
            "title_fields": ["nom"], "columns": ["categorie", "quantite", "emplacement", "etat"],
            "search": ["nom", "categorie", "emplacement"], "filters": ["etat", "categorie"], "sort": ["nom", "quantite_desc"],
        },
        "rows": [
            {"nom": "Ordinateur portable 14 pouces", "categorie": "Informatique", "quantite": 18, "emplacement": "Salle 204", "etat": "Bon"},
            {"nom": "Vidéoprojecteur", "categorie": "Audiovisuel", "quantite": 4, "emplacement": "Réserve", "etat": "Bon"},
            {"nom": "Écran 24 pouces", "categorie": "Informatique", "quantite": 22, "emplacement": "Salle 204", "etat": "Neuf"},
            {"nom": "Imprimante laser", "categorie": "Bureautique", "quantite": 2, "emplacement": "Secrétariat", "etat": "À réparer"},
            {"nom": "Routeur Wi-Fi", "categorie": "Réseau", "quantite": 6, "emplacement": "Local technique", "etat": "Bon"},
            {"nom": "Casque audio", "categorie": "Audiovisuel", "quantite": 12, "emplacement": "Réserve", "etat": "Hors service"},
        ],
    },
    "adherent": {
        "plural": "adherents", "label": ("adhérent", "adhérents"),
        "words": "adherent adherents adherente abonne abonnes club association salle_de_sport gym fitness licencie licencies",
        "fields": [
            _f("nom", required=True), _f("prenom", required=True), _f("email", "email", True), _f("telephone"),
            _f("abonnement", required=True, choices=["Mensuel", "Trimestriel", "Annuel"]),
            _f("date_inscription", "date", True),
        ],
        "site": {
            "kind": "annuaire", "layout": "grid", "icon": "users", "title": "Espace adhérents",
            "eyebrow": "Vie du club", "section": "Les adhérents",
            "tagline": "Suivez les adhérents, leur abonnement et leur date d'inscription.",
            "title_fields": ["prenom", "nom"], "subtitle": "abonnement", "badge": "date_inscription",
            "badge_prefix": "Depuis le ", "meta": ["email"],
            "search": ["nom", "prenom"], "filters": ["abonnement"], "sort": ["nom", "date_inscription_desc"],
            "private": ["telephone"],
        },
        "rows": [
            {"nom": "Chevalier", "prenom": "Emma", "email": "emma.chevalier@exemple.org", "telephone": "06 12 34 56 01", "abonnement": "Annuel", "date_inscription": "2026-09-02"},
            {"nom": "Haddad", "prenom": "Sami", "email": "sami.haddad@exemple.org", "telephone": "06 12 34 56 02", "abonnement": "Mensuel", "date_inscription": "2026-10-14"},
            {"nom": "Fontaine", "prenom": "Léa", "email": "lea.fontaine@exemple.org", "telephone": "06 12 34 56 03", "abonnement": "Trimestriel", "date_inscription": "2026-09-20"},
            {"nom": "Berrada", "prenom": "Mehdi", "email": "mehdi.berrada@exemple.org", "telephone": "06 12 34 56 04", "abonnement": "Annuel", "date_inscription": "2026-01-08"},
            {"nom": "Marchand", "prenom": "Chloé", "email": "chloe.marchand@exemple.org", "telephone": "06 12 34 56 05", "abonnement": "Mensuel", "date_inscription": "2026-11-25"},
            {"nom": "Diallo", "prenom": "Amadou", "email": "amadou.diallo@exemple.org", "telephone": "06 12 34 56 06", "abonnement": "Trimestriel", "date_inscription": "2026-06-11"},
        ],
    },
    "chambre": {
        "plural": "chambres", "label": ("chambre", "chambres"), "feminine": True,
        "words": "chambre chambres hotel hotels hotellerie hebergement hebergements gite gites auberge riad room rooms",
        "fields": [
            _f("numero", required=True),
            _f("type_chambre", required=True, choices=["Simple", "Double", "Suite", "Familiale"]),
            _f("capacite", "int", True, min=1, max=12), _f("prix_centimes", "int", True, min=0, max=10_000_000),
            _f("disponible", required=True, choices=["Oui", "Non"]),
        ],
        "site": {
            "kind": "vitrine", "layout": "grid", "icon": "bed", "title": "Hôtel : nos chambres",
            "eyebrow": "Séjour", "section": "Les chambres",
            "tagline": "Comparez les chambres par type, capacité et prix par nuit.",
            "title_fields": ["numero"], "subtitle": "type_chambre", "badge": "disponible", "badge_prefix": "Disponible : ",
            "meta": ["capacite"], "search": ["numero"], "filters": ["type_chambre", "disponible"],
            "sort": ["prix_asc", "prix_desc", "capacite_desc"],
        },
        "rows": [
            {"numero": "Chambre 101", "type_chambre": "Simple", "capacite": 1, "prix_centimes": 6_500, "disponible": "Oui"},
            {"numero": "Chambre 102", "type_chambre": "Double", "capacite": 2, "prix_centimes": 8_900, "disponible": "Oui"},
            {"numero": "Chambre 201", "type_chambre": "Double", "capacite": 2, "prix_centimes": 9_500, "disponible": "Non"},
            {"numero": "Chambre 202", "type_chambre": "Familiale", "capacite": 4, "prix_centimes": 13_900, "disponible": "Oui"},
            {"numero": "Suite Atlas", "type_chambre": "Suite", "capacite": 2, "prix_centimes": 21_000, "disponible": "Oui"},
            {"numero": "Suite Jardin", "type_chambre": "Suite", "capacite": 3, "prix_centimes": 24_500, "disponible": "Non"},
        ],
    },
    "plat": {
        "plural": "plats", "label": ("plat", "plats"),
        "words": "plat plats restaurant restaurants restauration pizzeria traiteur snack brasserie menu menus food",
        "fields": [
            _f("nom", required=True), _f("categorie", required=True, choices=["Entrée", "Plat", "Dessert", "Boisson"]),
            _f("description"), _f("prix_centimes", "int", True, min=0, max=1_000_000),
        ],
        "site": {
            "kind": "boutique", "layout": "grid", "icon": "utensils", "title": "La carte du restaurant",
            "eyebrow": "Commande en ligne", "section": "La carte",
            "tagline": "Composez votre repas, ajoutez les plats au panier et commandez en quelques clics.",
            "title_fields": ["nom"], "subtitle": "description", "badge": "categorie",
            "search": ["nom", "description"], "filters": ["categorie"], "sort": ["nom", "prix_asc", "prix_desc"],
        },
        "rows": [
            {"nom": "Salade de chèvre chaud", "categorie": "Entrée", "description": "Miel, noix et jeunes pousses", "prix_centimes": 890},
            {"nom": "Briouates aux légumes", "categorie": "Entrée", "description": "Feuilles croustillantes, sauce au yaourt", "prix_centimes": 750},
            {"nom": "Couscous aux sept légumes", "categorie": "Plat", "description": "Semoule fine, bouillon parfumé", "prix_centimes": 1_590},
            {"nom": "Burger maison", "categorie": "Plat", "description": "Bœuf, cheddar affiné, frites fraîches", "prix_centimes": 1_450},
            {"nom": "Pizza quatre saisons", "categorie": "Plat", "description": "Champignons, artichauts, olives", "prix_centimes": 1_290},
            {"nom": "Fondant au chocolat", "categorie": "Dessert", "description": "Cœur coulant, crème anglaise", "prix_centimes": 690},
            {"nom": "Salade d'oranges à la cannelle", "categorie": "Dessert", "description": "Fleur d'oranger et amandes", "prix_centimes": 550},
            {"nom": "Citronnade maison", "categorie": "Boisson", "description": "Citron pressé et menthe fraîche", "prix_centimes": 390},
        ],
    },
    "depense": {
        "plural": "depenses", "label": ("dépense", "dépenses"), "feminine": True,
        "words": "depense depenses budget budgets comptabilite frais expense expenses",
        "fields": [
            _f("libelle", required=True),
            _f("categorie", required=True, choices=["Alimentation", "Logement", "Transport", "Loisirs", "Santé", "Autre"]),
            _f("montant_centimes", "int", True, min=0, max=1_000_000_000), _f("date", "date", True),
        ],
        "site": {
            "kind": "registre", "layout": "table", "icon": "receipt", "title": "Suivi des dépenses",
            "eyebrow": "Budget", "section": "Toutes les dépenses", "price_stat": "sum",
            "tagline": "Notez chaque dépense et gardez un œil sur le total par catégorie.",
            "title_fields": ["libelle"], "columns": ["categorie", "date", "montant_centimes"],
            "search": ["libelle"], "filters": ["categorie"], "sort": ["date_desc", "montant_centimes_desc"], "create": True,
        },
        "rows": [
            {"libelle": "Courses de la semaine", "categorie": "Alimentation", "montant_centimes": 6_840, "date": "2026-12-05"},
            {"libelle": "Loyer de décembre", "categorie": "Logement", "montant_centimes": 62_000, "date": "2026-12-01"},
            {"libelle": "Abonnement de transport", "categorie": "Transport", "montant_centimes": 4_300, "date": "2026-12-02"},
            {"libelle": "Cinéma", "categorie": "Loisirs", "montant_centimes": 1_900, "date": "2026-12-08"},
            {"libelle": "Pharmacie", "categorie": "Santé", "montant_centimes": 1_450, "date": "2026-12-10"},
            {"libelle": "Manuel de statistiques", "categorie": "Autre", "montant_centimes": 3_500, "date": "2026-12-12"},
        ],
    },
}

_WORD_TO_ENTITY = {word: entity for entity, item in CATALOG.items() for word in item["words"].split()}
_PHRASES = sorted((w for w in _WORD_TO_ENTITY if "_" in w), key=len, reverse=True)

# Mots qui annoncent une collection sans la nommer : « inventaire du matériel », « catalogue de films ».
CONTAINER_WORDS = frozenset(
    "agenda annuaire base carnet catalogue collection fichier inventaire planning registre repertoire "
    "crud enregistrer stocker lister organiser administrer nouveau nouvelle simple petit petite mini "
    "mes mon ma nos notre je veux voudrais souhaite besoin moi svp merci stp projet "
    "clone copie comme type style genre version equivalent".split()
)
INVARIABLE = frozenset("cours bus avis pays colis devis repas temps tapis souris bras mois choix prix voix noix".split())
RESERVED_RESOURCES = frozenset({"admin", "site", "style", "static", "id"})


# Libellés accentués des cinq domaines du classificateur (les autres viennent du catalogue).
DOMAIN_LABELS = {
    "etudiant": ("étudiant", "étudiants"), "livre": ("livre", "livres"), "produit": ("produit", "produits"),
    "tache": ("tâche", "tâches"), "employe": ("employé", "employés"),
}
FEMININE = {"tache"} | {entity for entity, item in CATALOG.items() if item.get("feminine")}


def entity_label(entity: str) -> tuple[str, str] | None:
    item = CATALOG.get(entity)
    return item["label"] if item else DOMAIN_LABELS.get(entity)


def article(entity: str) -> str:
    return "une" if entity in FEMININE else "un"


def merge_fields(base: list[dict], described: list[dict]) -> list[dict]:
    """Champs d'un sujet connu, complétés par ceux que la demande décrit en plus (facultatifs)."""
    names = {f["name"] for f in base}
    stems = names | {n.removesuffix("_centimes") for n in names}
    extra = [dict(f, required=bool(f.get("choices"))) for f in described
             if f["name"] not in names and singular_of(f["name"]) not in stems
             and f["name"].removesuffix("_centimes") not in stems]
    return [dict(f) for f in base] + extra


# ---------------------------------------------------------------------------
# Mini-jeux
# ---------------------------------------------------------------------------
GAMES = [
    {"id": "esquive", "label": "Esquive", "words": "arcade esquive esquiver action vaisseau course plateforme video obstacle obstacles",
     "hint": "Déplacez-vous avec ← → ou la souris : évitez les blocs, attrapez les étoiles. Trois vies."},
    {"id": "memoire", "label": "Mémoire", "words": "memory memoire paires paire cartes carte puzzle",
     "hint": "Retournez deux cartes identiques. Moins vous faites d'essais, plus le score est élevé."},
    {"id": "quiz", "label": "Quiz", "words": "quiz quizz qcm question questions culture devinette devinettes",
     "hint": "Six questions sur le numérique. Répondez juste et vite pour gagner le bonus."},
    {"id": "reflexes", "label": "Réflexes", "words": "reflexe reflexes rapidite vitesse clic clics cible cibles",
     "hint": "Cliquez la case allumée avant qu'elle ne se déplace. 20 secondes, +10 par cible."},
]
NAMED_GAMES = frozenset(
    "minecraft fortnite gta fifa mario pokemon tetris pacman pac_man zelda call_of_duty roblox candy_crush among_us "
    "sonic league_of_legends valorant pubg clash_royale clash_of_clans angry_birds flappy_bird overwatch sims "
    "counter_strike street_fighter mortal_kombat world_of_warcraft elden_ring".split()
)
HEAVY_GAME_WORDS = frozenset("3d multijoueur multiplayer fps rpg mmo mmorpg monde_ouvert open_world unity unreal vr console".split())

# Questions originales du quiz (réponse : indice dans « choices »).
QUIZ = [
    {"q": "Que signifie le sigle « API » ?", "choices": ["Interface de programmation d'applications", "Adresse de protocole Internet", "Algorithme de prédiction itératif", "Application pour Internet"], "answer": 0},
    {"q": "Quel code HTTP indique qu'une ressource est introuvable ?", "choices": ["200", "201", "404", "500"], "answer": 2},
    {"q": "Dans une base SQL, à quoi sert une requête paramétrée ?", "choices": ["Accélérer l'affichage", "Empêcher l'injection SQL", "Compresser les données", "Chiffrer la base"], "answer": 1},
    {"q": "Que mesure le coefficient R² d'une régression ?", "choices": ["Le temps d'entraînement", "Le nombre de variables", "La part de variance expliquée", "Le taux d'erreurs de saisie"], "answer": 2},
    {"q": "Quel outil sert à empaqueter une application dans un conteneur ?", "choices": ["Git", "Docker", "SQLite", "JSON"], "answer": 1},
    {"q": "Dans un système multi-agents, que fait l'orchestrateur ?", "choices": ["Il écrit tout le code", "Il remplace les tests", "Il coordonne les agents", "Il stocke les images"], "answer": 2},
    {"q": "Que protège une politique CSP dans un site web ?", "choices": ["Contre l'exécution de scripts non autorisés", "Contre les coupures réseau", "Contre la perte de mot de passe", "Contre les doublons en base"], "answer": 0},
    {"q": "Quelle méthode HTTP sert habituellement à créer une ressource ?", "choices": ["GET", "DELETE", "POST", "HEAD"], "answer": 2},
    {"q": "Que signifie « CRUD » ?", "choices": ["Créer, lire, modifier, supprimer", "Copier, renommer, utiliser, déplacer", "Compiler, relier, unifier, déployer", "Chiffrer, router, uniformiser, décoder"], "answer": 0},
    {"q": "À quoi sert la validation croisée ?", "choices": ["À traduire un modèle", "À estimer la qualité d'un modèle sur plusieurs découpages", "À nettoyer une base", "À accélérer un serveur"], "answer": 1},
    {"q": "Quel format échange le plus souvent une API REST ?", "choices": ["PDF", "JSON", "MP4", "DOCX"], "answer": 1},
    {"q": "Que fait un test d'intégration ?", "choices": ["Il vérifie plusieurs composants ensemble", "Il mesure la taille du code", "Il colore le journal", "Il supprime les données"], "answer": 0},
]

GAME_FIELDS = [
    _f("joueur", required=True),
    _f("jeu", required=True, choices=[g["label"] for g in GAMES]),
    _f("points", "int", True, min=0, max=100_000),
]
GAME_SITE = {
    "kind": "jeu", "layout": "table", "icon": "gamepad", "title": "Salle d'arcade",
    "eyebrow": "Mini-jeux", "section": "Classement", "title_label": "Joueur",
    "tagline": "Quatre mini-jeux dans le navigateur : jouez, enregistrez votre score et grimpez au classement.",
    "title_fields": ["joueur"], "subtitle": "jeu", "columns": ["jeu", "points"], "search": ["joueur"], "filters": ["jeu"],
    "sort": ["points_desc", "joueur"],
}
GAME_ROWS = [
    {"joueur": "Ada", "jeu": "Esquive", "points": 640}, {"joueur": "Linus", "jeu": "Mémoire", "points": 780},
    {"joueur": "Grace", "jeu": "Quiz", "points": 720}, {"joueur": "Alan", "jeu": "Réflexes", "points": 150},
    {"joueur": "Margaret", "jeu": "Esquive", "points": 410}, {"joueur": "Dennis", "jeu": "Quiz", "points": 540},
    {"joueur": "Hedy", "jeu": "Mémoire", "points": 620}, {"joueur": "Tim", "jeu": "Réflexes", "points": 110},
]


def game_spec(request: str) -> dict:
    """Mini-jeu mis en avant selon les mots de la demande, et questions du quiz."""
    words = set(slug(request).split("_"))
    default = next((g["id"] for g in GAMES if g["id"] != "esquive" and words & set(g["words"].split())), "esquive")
    return {"default": default, "quiz": QUIZ,
            "games": [{"id": g["id"], "label": g["label"], "hint": g["hint"]} for g in GAMES]}


# ---------------------------------------------------------------------------
# Champs décrits librement
# ---------------------------------------------------------------------------
_ARTICLES = frozenset("le la les l un une des du de d son sa ses leur leurs the a an of their".split())
_FEATURE_WORDS = frozenset(
    "panier paiement paiements commande commandes compte comptes connexion authentification login inscription "
    "recherche filtre filtres tri pagination administration admin dashboard statistiques graphiques notification "
    "notifications api interface site formulaire formulaires tests test docker deploiement securite "
    "design responsive classement score scores niveaux".split()
)
_SQL_RESERVED = frozenset(
    "add all alter and as asc between by case check column commit create default delete desc distinct drop else end "
    "exists from group having in index insert into is join key like limit not null on or order primary references "
    "select set table then to transaction union unique update values when where id".split()
)
_INTRO = re.compile(
    r"(?i)(?:\b(?:avec|contenant|comprenant|ayant|incluant|with)\b|\b(?:champs?|attributs?|colonnes?|propri[ée]t[ée]s|fields?)\b\s*:?|:)")
_LEAD = re.compile(
    r"(?i)^\s*(?:(?:les|des|comme|pour|the)\s+)?(?:(?:champs?|attributs?|colonnes?|propri[ée]t[ée]s|informations?|fields?)\s*)?"
    r"(?:suivante?s?\s*)?:?\s*")
_SPLIT = re.compile(r"\s*(?:,|;|/|\bet\b|\band\b|\bainsi\s+que\b|\bpuis\b)\s*", re.I)

_EMAIL_WORDS = {"email", "mail", "courriel"}
_DATE_WORDS = {"date", "jour", "echeance", "naissance", "anniversaire", "debut", "fin", "deadline"}
_MONEY_WORDS = {"prix", "tarif", "tarifs", "montant", "cout", "loyer", "salaire", "budget", "remuneration", "price"}
_YES_NO_WORDS = {"disponible", "actif", "active", "valide", "paye", "payee", "adopte", "termine", "publie", "ouvert"}
_INT_BOUNDS = {
    "age": (0, 150), "annee": (1800, 2100), "year": (1800, 2100), "note": (0, 20), "priorite": (1, 5),
    "etoiles": (0, 5), "pourcentage": (0, 100),
}
_INT_WORDS = {
    "quantite", "stock", "nombre", "nb", "kilometrage", "km", "duree", "minutes", "heures", "score", "points", "places",
    "capacite", "surface", "superficie", "poids", "taille", "pages", "etage", "pieces", "portions", "calories",
    "effectif", "quantity", "count", "vues", "likes", "exemplaires",
}
STATUS_CHOICES = ["a_faire", "en_cours", "termine"]


def _field_from(text: str) -> dict | None:
    """« date de naissance » → {"name": "date_naissance", "type": "date", …} ; None si ce n'est pas un champ."""
    label = re.sub(r"[.!?]+$", "", text.strip())
    label = re.sub(r"\(.*?\)", "", label).strip()
    words = [w for w in slug(label).split("_") if w and w not in _ARTICLES]
    if not 1 <= len(words) <= 3 or len("_".join(words)) > 30 or words[0].isdigit():
        return None
    if set(words) & _FEATURE_WORDS:
        return None
    # « avec produits et commandes » énumère des entités, pas des champs ; « client » (singulier) reste un champ.
    if any(w.endswith("s") and (w in _WORD_TO_ENTITY or singular_of(w) in DOMAIN_SYNONYMS) for w in words):
        return None
    name = "_".join(words)
    field = {"name": name, "type": "str", "required": False, "label": label[:1].upper() + label[1:]}
    keys = set(words)
    if keys & _EMAIL_WORDS or name in ("e_mail", "adresse_mail"):
        field["type"] = "email"
    elif keys & _MONEY_WORDS:
        field.update(type="int", min=0, max=1_000_000_000, name=name if name.endswith("_centimes") else name + "_centimes")
    elif keys & _DATE_WORDS:
        field["type"] = "date"
    elif keys & set(_INT_BOUNDS):
        low, high = _INT_BOUNDS[next(w for w in words if w in _INT_BOUNDS)]
        field.update(type="int", min=low, max=high)
    elif keys & _INT_WORDS:
        field.update(type="int", min=0, max=1_000_000)
    elif name in ("statut", "status", "etat_avancement"):
        field.update(name="statut", required=True, choices=list(STATUS_CHOICES))
    elif keys & _YES_NO_WORDS:
        field.update(required=True, choices=["Oui", "Non"])
    if field["name"] in _SQL_RESERVED:
        field["name"] = "champ_" + field["name"]
    return field


def parse_fields(request: str) -> tuple[list[dict], str]:
    """Champs décrits dans la demande et texte qui les précède (le sujet). ([], demande) si aucun."""
    inside = re.search(r"\(([^()]*[,;][^()]*)\)", request)
    if inside:
        head, body = request[:inside.start()], inside.group(1)
    else:
        intro = _INTRO.search(request)
        if not intro:
            return [], request
        head, body = request[:intro.start()], _LEAD.sub("", request[intro.end():], count=1)
    fields, seen = [], set()
    for part in _SPLIT.split(body):
        field = _field_from(part) if part.strip() else None
        if field and field["name"] not in seen:
            seen.add(field["name"])
            fields.append(field)
    if len(fields) < 2:
        return [], request
    fields = fields[:12]
    first_text = next((i for i, f in enumerate(fields) if f["type"] == "str" and "choices" not in f), None)
    if first_text is None:  # le premier champ sert de titre et doit être un texte
        fields.insert(0, {"name": "nom", "type": "str", "required": True, "label": "Nom"})
    else:
        fields.insert(0, fields.pop(first_text))
    fields[0]["required"] = True
    return fields, head.strip() or request


# ---------------------------------------------------------------------------
# Reconnaissance du sujet
# ---------------------------------------------------------------------------
def _words(text: str) -> list[str]:
    """Mots de la demande ; les expressions du catalogue (« salle de sport ») sont regroupées."""
    flat = f"_{slug(text)}_"
    for phrase in _PHRASES:
        flat = flat.replace(f"_{phrase}_", f"_{phrase.replace('_', '~')}_")
    return [w.replace("~", "_") for w in flat.strip("_").split("_") if w]


def singular_of(word: str) -> str:
    if word in INVARIABLE or len(word) < 3:
        return word
    if word.endswith("aux") and len(word) > 4:
        return word[:-3] + "al"
    return word[:-1] if word.endswith(("s", "x")) else word


def free_noun(text: str, described: bool) -> tuple[str, str] | None:
    """Entité libre, par ordre de confiance : nom qui suit un mot de gestion (« gérer mes plantes »),
    premier nom au pluriel (« site pour mes plantes »), ou premier nom si la demande décrit des champs.

    Retourne (singulier, ressource). « Application météo » ne nomme aucune collection : None.
    """
    managed = plural = first = None
    after_manage = False
    for word in _words(text):
        if word in MANAGE_WORDS:
            after_manage = True
            continue
        if word in GENERIC_WORDS or word in CONTAINER_WORDS or word.isdigit() or len(word) < 3:
            continue
        if word in _NOT_ENTITIES:  # « clone de Netflix », « application météo » : pas une collection à gérer
            continue
        first = first or word
        if after_manage and not managed:
            managed = word
        if not plural and word.endswith(("s", "aux", "eux", "oux")) and word not in INVARIABLE:
            plural = word
    word = managed or plural or (first if described else None)
    if not word:
        return None
    singular = singular_of(word)
    resource = word if word != singular or word in INVARIABLE else word + "s"
    if resource in RESERVED_RESOURCES or singular in RESERVED_RESOURCES:
        resource = singular + "_items"
    return singular[:40], resource[:40]


# ---------------------------------------------------------------------------
# Périmètre : ce que le système ne sait pas faire
# ---------------------------------------------------------------------------
# (mots ou expressions, libellé, explication, bloquant) — « bloquant » : sans sujet reconnu par ailleurs,
# la demande est refusée au lieu de produire un projet qui n'y répond pas.
SCOPE_RULES = [
    ("meteo weather bourse trading crypto bitcoin gps itineraire geolocalisation temps_reel carte_interactive traduction traducteur",
     "des données externes en temps réel",
     "Le site généré ne lit que sa propre base : il n'interroge aucun service extérieur (météo, cartes, cours de bourse…).", True),
    ("chatbot chatgpt llm assistant_virtuel ia_generative generation_d_images reconnaissance_vocale reconnaissance_faciale "
     "reconnaissance_d_image deep_learning reseau_de_neurones",
     "une IA générative ou de reconnaissance",
     "Les modèles intégrés sont volontairement petits : un classificateur de texte et une régression sur données tabulaires.", True),
    ("streaming visioconference visio webcam montage_video lecteur_video musique_en_ligne chat_en_direct messagerie_instantanee",
     "du streaming ou de la communication en direct",
     "Le serveur généré répond à des requêtes HTTP simples : pas de flux audio ou vidéo, ni de messagerie instantanée.", True),
    ("systeme_d_exploitation compilateur antivirus navigateur_web pilote driver arduino robot firmware embarque "
     "application_de_bureau logiciel_de_bureau",
     "un logiciel système ou embarqué",
     "Le système produit des applications web (site, API, base de données), pas de logiciel système ni de programme embarqué.", True),
    ("site_vitrine portfolio cv landing_page page_d_accueil blog",
     "un site de contenu (vitrine, blog, portfolio)",
     "Le système génère des applications de gestion de données, pas des pages rédactionnelles.", True),
    ("application_mobile appli_mobile app_mobile android ios iphone apk flutter react_native kotlin swift",
     "une application mobile native",
     "Un site web responsive, utilisable sur téléphone, est généré à la place d'une application Android ou iOS.", False),
    ("paiement paiements stripe paypal carte_bancaire cb",
     "le paiement en ligne",
     "Aucun paiement réel n'est intégré : une boutique enregistre la commande, sans encaissement.", False),
    ("connexion authentification login inscription compte comptes mot_de_passe utilisateurs roles",
     "les comptes utilisateurs",
     "Pas d'inscription ni de connexion : seule la liste des commandes d'une boutique est protégée par un jeton.", False),
    ("facebook instagram tiktok twitter whatsapp snapchat youtube netflix spotify uber airbnb amazon reseau_social",
     "la reproduction d'un service existant",
     "Le système ne copie pas un service existant : il génère un site de gestion sur le sujet reconnu.", False),
    ("upload photos images pdf export notification notifications emails sms multilingue",
     "des fonctions annexes (fichiers, notifications, export…)",
     "Ces fonctions ne sont pas générées : le site gère des données saisies dans des formulaires.", False),
]
_SCOPE_PHRASES = sorted({w for rule in SCOPE_RULES for w in rule[0].split() if "_" in w}
                        | {w for w in NAMED_GAMES | HEAVY_GAME_WORDS if "_" in w}, key=len, reverse=True)


# Mots des limites bloquantes, services et jeux existants : jamais pris pour une entité à gérer.
_NOT_ENTITIES = (NAMED_GAMES | {w for rule in SCOPE_RULES if rule[3] or "netflix" in rule[0] for w in rule[0].split()})


def _scope_words(text: str) -> set[str]:
    flat = f"_{slug(text)}_"
    found = {p for p in _SCOPE_PHRASES if f"_{p}_" in flat}
    return found | set(flat.strip("_").split("_"))


def analyse_scope(request: str, game: bool = False) -> dict:
    """Limites touchées par la demande : {"blocking": [...], "warnings": [...]} (libellé + explication)."""
    words = _scope_words(request)
    blocking, warnings = [], []
    for vocabulary, label, text, hard in SCOPE_RULES:
        if words & set(vocabulary.split()):
            (blocking if hard else warnings).append({"label": label, "text": text})
    if game:
        if words & NAMED_GAMES:
            warnings.append({"label": "la reproduction d'un jeu existant",
                             "text": "Un jeu du commerce n'est pas recopié : des mini-jeux originaux sont proposés à la place."})
        if words & HEAVY_GAME_WORDS:
            warnings.append({"label": "un jeu 3D ou multijoueur",
                             "text": "Les mini-jeux générés sont en 2D, pour un joueur, dans le navigateur."})
    return {"blocking": blocking, "warnings": warnings}


SUGGESTIONS = [
    "Créer une API de gestion des étudiants",
    "Gérer des voitures avec marque, modèle, année et prix",
    "Site de réservation pour un restaurant",
    "Créer un jeu vidéo",
]


def capabilities() -> dict:
    """Ce que le système sait faire et ce qu'il ne fait pas (affiché par le studio et « main.py --capacites »)."""
    return {
        "domains": [
            {"label": "Étudiants", "detail": "dataset réel de 649 élèves et prédiction ML"},
            {"label": "Livres", "detail": "catalogue de bibliothèque"},
            {"label": "Produits", "detail": "boutique avec panier et commandes"},
            {"label": "Tâches", "detail": "tableau kanban"},
            {"label": "Employés", "detail": "annuaire du personnel"},
        ],
        "catalog": [item["label"][1].capitalize() for item in CATALOG.values()],
        "games": [g["label"] for g in GAMES],
        "free": "Tout autre sujet décrit par ses champs : « Gérer des plantes avec nom, espèce, arrosage et prix ».",
        "limits": [
            "Une seule entité principale par projet",
            "Pas de comptes utilisateurs ni de paiement en ligne",
            "Pas d'application mobile native, de 3D, ni de données externes en temps réel",
            "Le sujet est reconnu par un modèle entraîné ; le code, lui, vient de gabarits : aucun LLM n'est appelé",
            "Modèle ML disponible pour le seul domaine doté d'un dataset (étudiants)",
        ],
        "examples": SUGGESTIONS,
        "nlp": _nlp_summary(),
    }


def _nlp_summary() -> dict | None:
    """Entraînement et évaluation du modèle NLP qui reconnaît le sujet (None sans évaluation à jour)."""
    evaluation = request_evaluation()
    if not evaluation:
        return None
    return dict(evaluation_summary(), requests=evaluation["train"]["requests"], classes=evaluation["train"]["classes"],
                handwritten=evaluation["train"]["handwritten"], generated=evaluation["train"]["generated"])


# ---------------------------------------------------------------------------
# Données de démonstration pour les entités libres
# ---------------------------------------------------------------------------
_SAMPLES = {
    "prenom": ["Claire", "Yassine", "Sophie", "Thomas", "Nadia", "Lucas"],
    "ville": ["Casablanca", "Lyon", "Rabat", "Paris", "Marrakech", "Toulouse"],
    "pays": ["Maroc", "France", "Belgique", "Canada", "Sénégal", "Suisse"],
    "couleur": ["Bleu", "Rouge", "Vert", "Noir", "Blanc", "Jaune"],
    "telephone": [f"06 12 34 56 0{i}" for i in range(1, 7)],
    "adresse": [f"{n} rue des Lilas" for n in (4, 12, 27, 33, 48, 51)],
}
_PEOPLE = ["Martin", "Benali", "Dubois", "Leroy", "Amrani", "Petit"]


def sample_value(field: dict, index: int, noun: str, person: bool):
    """Valeur plausible et valide pour un champ (ligne n° index, à partir de 0)."""
    name, n = field["name"], index + 1
    if field.get("choices"):
        return field["choices"][index % len(field["choices"])]
    if field["type"] == "email":
        return f"contact{n}@exemple.org"
    if field["type"] == "date":
        return f"2027-{(index * 2) % 12 + 1:02d}-{(index * 5) % 27 + 1:02d}"
    if field["type"] == "int":
        low, high = field.get("min", 0), field.get("max", 1_000_000)
        if name.endswith("_centimes"):
            value = [1990, 4900, 12900, 2490, 7900, 15900][index % 6]
        elif "annee" in name or "year" in name:
            value = 2019 + index
        else:
            value = low + [3, 12, 7, 25, 18, 9][index % 6]
        return max(low, min(high, value))
    if name == "nom" and person:
        return _PEOPLE[index % len(_PEOPLE)]
    if name in _SAMPLES:
        return _SAMPLES[name][index % len(_SAMPLES[name])]
    base = noun if name in ("nom", "titre", "libelle", "intitule", "name", "title") else field.get("label") or name.replace("_", " ")
    return f"{base[:1].upper()}{base[1:]} {n}"


def original_label(request: str, singular: str, plural: str) -> tuple[str, str]:
    """Nom d'une entité libre tel que l'utilisateur l'a écrit, accents compris : (« espèce », « espèces »)."""
    for word in re.findall(r"[^\W\d_]+", request):
        word = word.lower()
        if slug(word) == plural and plural != singular:
            if plural.endswith("aux") and singular.endswith("al"):
                return word[:-3] + "al", word
            return (word[:-1], word) if word[-1] in "sx" else (word, word)
        if slug(word) == singular:
            return word, word if plural == singular else word + "s"
    return singular.replace("_", " "), plural.replace("_", " ")


def demo_rows(entity: str, fields: list[dict], known_rows: list[dict] | None = None, count: int = 6,
              noun: str | None = None) -> list[dict]:
    """Lignes de démonstration conformes aux champs : celles du sujet si elles existent, complétées au besoin."""
    known_rows = known_rows or []
    person = any(f["name"] == "prenom" for f in fields)
    noun = noun or (entity_label(entity) or (entity.replace("_", " "),))[0]
    rows = []
    for i in range(len(known_rows) or count):
        base = known_rows[i] if i < len(known_rows) else {}
        row = {}
        for f in fields:
            value = base.get(f["name"])
            if value is None and (f["required"] or not known_rows):
                value = sample_value(f, i, noun, person)
            if value is not None:
                row[f["name"]] = value
        rows.append(row)
    return rows
