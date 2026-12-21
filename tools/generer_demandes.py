"""Construit data/demandes.csv : le dataset d'entraînement du modèle NLP de l'Analyste.

Aucun dataset public de demandes de projets en français n'existe : celui-ci est construit par l'équipe.
Chaque classe (les 20 sujets, « jeu » et « hors_perimetre ») est décrite par du vocabulaire et des
phrases rédigées à la main ; le script les combine avec des tournures de demande et du bruit réaliste
(accents oubliés, minuscules, fautes de frappe, formules de politesse). Le tirage est déterministe.

    python tools/generer_demandes.py            # réécrit data/demandes.csv
    python main.py --evaluation-nlp             # à relancer ensuite : réévalue le modèle
    python tools/generer_demandes.py --verifier # vérifie que le fichier présent est bien celui du script

Le jeu de test data/demandes_test.csv est, lui, rédigé à la main et n'est jamais produit par ce script.
"""
from __future__ import annotations

import csv
import random
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SEED = 2026
PER_CLASS = 150         # demandes générées par sujet
PER_SPECIAL = 220       # demandes générées pour « jeu » et « hors_perimetre » (vocabulaire plus dispersé)

# ---------------------------------------------------------------------------
# Vocabulaire par classe
#   items    : ce qui est géré (au pluriel)            -> « Gestion des {items} »
#   places   : lieu ou activité qui implique le sujet   -> « Site web pour {place} »
#   english  : formulations anglaises                   -> « {english} management app »
#   phrases  : demandes complètes rédigées à la main (toutes reprises)
# ---------------------------------------------------------------------------
CLASSES: dict[str, dict] = {
    "etudiant": {
        "items": ["étudiants", "élèves", "lycéens", "apprenants", "collégiens", "notes des élèves", "absences des étudiants",
                  "bulletins scolaires"],
        "places": ["une école", "une université", "un lycée", "un collège", "un établissement scolaire", "une école d'ingénieurs"],
        "english": ["students", "student grades", "school pupils"],
        "phrases": [
            "Prédire la réussite scolaire des élèves", "Suivre la scolarité et les moyennes des étudiants",
            "Application de vie scolaire : notes, absences et bulletins", "Dossier étudiant avec notes et filière",
            "Plateforme universitaire pour les inscriptions des étudiants", "Gestion de la scolarité",
            "Qui va réussir son année ? Prédiction de la note finale des élèves", "Relevés de notes d'une promotion",
            "Suivi pédagogique des élèves d'une classe de terminale", "Student performance dashboard",
        ],
    },
    "livre": {
        "items": ["livres", "ouvrages", "romans", "bouquins", "bandes dessinées", "mangas", "emprunts de livres"],
        "places": ["une bibliothèque", "une médiathèque", "une librairie", "une bibliothèque municipale", "ma bibliothèque personnelle"],
        "english": ["books", "library books", "book collection"],
        "phrases": [
            "Suivre mes lectures et les romans que j'ai lus", "Catalogue de livres par auteur et ISBN",
            "Prêt de livres dans une bibliothèque de quartier", "Library management system",
            "Référencer les ouvrages d'un éditeur", "Collection de mangas et de bandes dessinées",
            "Livres disponibles en salle de lecture", "Ma pile de livres à lire",
            "Fonds d'une bibliothèque universitaire : titres, auteurs et années",
        ],
    },
    "produit": {
        "items": ["produits", "articles", "marchandises", "stocks", "articles en rayon", "références produit"],
        "places": ["une boutique", "un magasin", "une boutique en ligne", "un site e-commerce", "un entrepôt", "une épicerie",
                   "un supermarché", "un commerce de proximité"],
        "english": ["products", "store inventory", "online shop"],
        "phrases": [
            "creer un site ecommerce", "Système de gestion de stock", "Vendre mes articles en ligne avec un panier",
            "Site marchand avec panier et commandes", "E-commerce website with cart and checkout",
            "Inventaire d'un magasin : quantités et prix de vente", "Fiches produit avec prix et stock disponible",
            "Réapprovisionnement des stocks d'un entrepôt", "Boutique de jeux vidéo",
            "Magasin de jeux vidéo en ligne", "Catalogue commercial avec tarifs et références",
        ],
        # « Boutique de … » : c'est une boutique, quel que soit ce qu'elle vend.
        "shop_goods": ["vêtements", "chaussures", "bijoux", "téléphones", "jouets", "meubles", "cosmétiques", "montres", "jeux vidéo", "consoles et jeux vidéo",
                       "accessoires de mode", "produits artisanaux", "pièces détachées", "articles de sport"],
    },
    "tache": {
        "items": ["tâches", "tickets", "tickets de support", "sprints", "actions à réaliser", "livrables", "choses à faire"],
        "places": ["un projet kanban", "une équipe agile", "une todo list", "un backlog de projet"],
        "english": ["tasks", "todo list", "project tickets"],
        "phrases": [
            "Gestion de projet kanban", "Application todo list", "To-do list pour organiser ma semaine",
            "Planifier les tâches de l'équipe par priorité", "Suivi des bugs et tickets techniques",
            "Tableau kanban : à faire, en cours, terminé", "Liste des choses à faire avec échéance",
            "Task manager with priorities and deadlines", "Gestionnaire de tâches quotidiennes",
            "Organiser mon travail en tâches avec un statut", "Suivi d'avancement des sprints",
        ],
    },
    "employe": {
        "items": ["employés", "salariés", "collaborateurs", "membres du personnel", "effectifs de l'entreprise"],
        "places": ["un service RH", "un département des ressources humaines", "la direction des ressources humaines"],
        "english": ["employees", "staff", "HR"],
        "phrases": [
            "application RH", "Gestion des ressources humaines", "Annuaire du personnel",
            "Logiciel RH pour suivre les postes et les salaires", "Organigramme et fiches des salariés",
            "HR management system for employees", "Suivi des embauches et des contrats de travail",
            "Trombinoscope des collaborateurs de la société", "Gestion de la paie et des salariés",
            "Staff directory with job title and department", "Fiches du personnel : poste, département et salaire",
        ],
    },
    "voiture": {
        "items": ["voitures", "véhicules", "automobiles", "voitures d'occasion", "autos", "véhicules de location"],
        "places": ["un garage", "une concession automobile", "un concessionnaire", "un parc automobile",
                   "une agence de location de voitures"],
        "english": ["cars", "vehicles", "car dealership"],
        "phrases": [
            "Parc de véhicules d'une entreprise : marque, modèle et kilométrage", "Site d'annonces de voitures d'occasion",
            "Location de voitures : liste des véhicules disponibles", "Car dealership inventory website",
            "Fiches des automobiles en vente dans ma concession", "Suivre l'entretien des véhicules du garage",
            "Flotte automobile de la société",
        ],
    },
    "client": {
        "items": ["clients", "prospects", "contacts clients", "clientes"],
        "places": ["un CRM", "un fichier clients", "un portefeuille clients"],
        "english": ["customers", "CRM", "customer contacts"],
        "phrases": [
            "CRM simple pour suivre mes prospects", "Fichier clients d'un artisan", "Carnet d'adresses de ma clientèle",
            "Customer relationship management tool", "Suivre la relation client et les prospects",
            "Base clients avec nom, email et téléphone", "Mini CRM pour une agence", "Relances commerciales de mes prospects",
            "Gestion de la clientèle d'un cabinet de conseil",
        ],
    },
    "film": {
        "items": ["films", "séries", "films et séries", "courts-métrages", "documentaires", "longs-métrages"],
        "places": ["un cinéma", "une cinémathèque", "une vidéothèque", "un ciné-club"],
        "english": ["movies", "films", "movie collection"],
        "phrases": [
            "Ma collection de films avec réalisateur et année", "Liste des films à voir",
            "Programme des films à l'affiche d'un cinéma", "Movie catalog website", "Noter les séries que j'ai regardées",
            "Vidéothèque personnelle", "Clone de Netflix pour gérer mes films", "Filmothèque classée par genre et par note",
        ],
    },
    "recette": {
        "items": ["recettes", "recettes de cuisine", "recettes de desserts", "recettes végétariennes", "recettes de gâteaux"],
        "places": ["un blog de cuisine", "un carnet de recettes", "un livre de recettes", "un site de cuisine"],
        "english": ["recipes", "cooking recipes", "recipe book"],
        "phrases": [
            "Blog de recettes de cuisine", "Partager mes recettes de gâteaux",
            "Site de cuisine avec ingrédients et temps de préparation", "Recipe book app",
            "Recettes classées par difficulté et temps de cuisson", "Idées de repas et recettes de la semaine",
            "Livre de recettes familial en ligne", "Gastronomie : mes recettes préférées",
        ],
    },
    "evenement": {
        "items": ["événements", "conférences", "concerts", "festivals", "spectacles", "séminaires"],
        "places": ["une agence événementielle", "une salle de concert", "un comité des fêtes", "un organisateur d'événements"],
        "english": ["events", "concerts", "conferences"],
        "phrases": [
            "Agenda des événements de la ville", "Programme des concerts de l'été",
            "Calendrier des conférences avec date et lieu", "Event listing website", "Annoncer les spectacles d'un théâtre",
            "Organisation d'un festival de musique", "Planning des séminaires de l'entreprise",
            "Programmation culturelle : dates, lieux et places disponibles",
        ],
    },
    "reservation": {
        "items": ["réservations", "rendez-vous", "prises de rendez-vous", "réservations de tables", "réservations de salles"],
        "places": ["un cabinet médical", "un salon de coiffure", "un cabinet dentaire", "un institut de beauté"],
        "english": ["bookings", "appointments", "reservations"],
        "phrases": [
            "Site de réservation pour un restaurant", "Réserver une table dans un restaurant",
            "Prise de rendez-vous en ligne pour un médecin", "Réservation de salles de réunion",
            "Booking system for a hair salon", "Système de réservation pour un hôtel",
            "Gérer les rendez-vous de mes patients", "Planning des rendez-vous d'un coiffeur",
            "Réservation de terrains de sport", "Appointment scheduling for a clinic",
        ],
    },
    "cours": {
        "items": ["cours en ligne", "formations", "tutoriels", "MOOC", "modules de formation", "cours du soir"],
        "places": ["un centre de formation", "une plateforme e-learning", "un organisme de formation", "une académie en ligne"],
        "english": ["courses", "online courses", "training courses"],
        "phrases": [
            "Catalogue de formations professionnelles", "Plateforme e-learning avec cours et niveaux",
            "Online course catalog", "Tutoriels classés par niveau et par durée", "Proposer mes cours particuliers de maths",
            "Offre de formation d'un organisme", "MOOC : liste des cours et durée", "Cours de langues en ligne",
        ],
    },
    "facture": {
        "items": ["factures", "devis", "factures clients", "factures impayées", "factures d'achat"],
        "places": ["un service de facturation"],
        "english": ["invoices", "billing", "invoicing"],
        "phrases": [
            "Logiciel de facturation pour auto-entrepreneur", "Suivre les factures payées et impayées",
            "Créer des devis et des factures", "Invoice management app", "Facturation des clients d'une PME",
            "Outil de facturation simple", "Suivi des devis envoyés aux clients", "Facturation mensuelle des prestations",
            "Registre des factures de l'année",
        ],
    },
    "bien": {
        "items": ["biens immobiliers", "appartements", "maisons", "logements", "villas", "annonces immobilières",
                  "appartements à louer", "maisons à vendre"],
        "places": ["une agence immobilière", "un agent immobilier", "un promoteur immobilier"],
        "english": ["real estate listings", "properties", "apartments"],
        "phrases": [
            "Site d'annonces immobilières", "Location d'appartements : loyers et surfaces",
            "Vitrine des biens à vendre d'une agence", "Real estate agency website",
            "Portail immobilier avec prix et superficie", "Gérer mon patrimoine immobilier locatif",
            "Gestion locative de plusieurs logements",
        ],
    },
    "animal": {
        "items": ["animaux", "chiens", "chats", "animaux à adopter", "animaux de compagnie", "chiens et chats"],
        "places": ["un refuge animalier", "une clinique vétérinaire", "une animalerie", "un vétérinaire", "un élevage canin"],
        "english": ["pets", "animals", "pet adoption"],
        "phrases": [
            "Adoption de chiens et de chats", "Fiches des animaux d'un refuge", "Pet adoption website",
            "Suivi des vaccins des animaux d'une clinique vétérinaire",
            "Site d'adoption pour une association de protection animale", "Carnet de santé de mes animaux de compagnie",
            "Animaux recueillis par le refuge : espèce, âge et statut",
        ],
    },
    "materiel": {
        "items": ["équipements", "ordinateurs", "appareils", "équipements informatiques", "postes informatiques", "machines"],
        "places": ["un parc informatique", "un service informatique"],
        "english": ["equipment", "IT assets", "devices"],
        "phrases": [
            "Inventaire du matériel informatique", "Parc informatique de l'entreprise", "Suivi du matériel prêté",
            "Gestion du matériel de chantier", "Equipment inventory tracker", "Prêt de matériel aux salariés",
            "Inventaire de l'outillage d'un atelier", "Recenser le matériel du laboratoire", "Gestion de parc informatique",
            "État du matériel : en service, en panne, en réparation", "inventaire du matériel",
            "Suivi du matériel audiovisuel", "Matériel informatique : ordinateurs, écrans et imprimantes",
        ],
    },
    "adherent": {
        "items": ["adhérents", "abonnés", "licenciés", "membres du club", "adhésions", "cotisations des adhérents"],
        "places": ["une association", "un club de sport", "une salle de sport", "un club de football",
                   "une association sportive", "une salle de fitness"],
        "english": ["members", "gym members", "club membership"],
        "phrases": [
            "Suivre les cotisations des adhérents", "Liste des membres de mon club de tennis", "Gym membership management",
            "Adhésions et abonnements d'une salle de sport", "Fichier des licenciés d'un club de judo",
            "Gestion des abonnés d'une salle de fitness", "Membres de l'association et date d'adhésion",
        ],
    },
    "chambre": {
        "items": ["chambres", "chambres d'hôtel", "hébergements", "gîtes", "chambres d'hôtes"],
        "places": ["un hôtel", "un gîte", "une auberge", "un riad", "une maison d'hôtes", "une résidence hôtelière"],
        "english": ["rooms", "hotel rooms", "hotel"],
        "phrases": [
            "Site d'un hôtel avec ses chambres et tarifs", "Hotel rooms website", "Présenter les chambres de mon riad",
            "Disponibilité des chambres d'une auberge de jeunesse", "Catalogue des hébergements d'un camping",
            "Hôtellerie : chambres, capacité et prix par nuit",
        ],
    },
    "plat": {
        "items": ["plats", "menus", "plats à emporter", "plats du jour", "pizzas"],
        "places": ["un restaurant", "une pizzeria", "un traiteur", "un snack", "une brasserie", "un food truck", "un fast-food"],
        "english": ["restaurant menu", "dishes", "food ordering"],
        "phrases": [
            "Carte du restaurant avec plats et prix", "Commander des plats à emporter", "Restaurant menu website",
            "Menu en ligne d'une pizzeria", "Commande en ligne pour un snack", "Présenter la carte d'un traiteur",
            "Restauration rapide : la carte et les prix",
        ],
    },
    "depense": {
        "items": ["dépenses", "frais", "notes de frais", "dépenses mensuelles", "dépenses du foyer"],
        "places": [],
        "english": ["expenses", "personal budget", "expense tracking"],
        "phrases": [
            "suivi de mes dépenses", "Gérer mon budget mensuel", "Suivre le budget familial", "Expense tracker",
            "Application de comptabilité personnelle", "Noter mes frais par catégorie",
            "Budget : où part mon argent chaque mois", "Tableau de mes dépenses et de mon budget",
            "Maîtriser les dépenses du foyer", "Personal budget app", "Comptabilité simple de mes dépenses",
            "Budget étudiant : loyer, courses et loisirs",
        ],
    },
}

# « Le sujet géré l'emporte sur le contexte » : « Gestion des réservations d'un hôtel » -> reservation.
NEUTRAL_CONTEXTS = ["une PME", "une startup", "mon entreprise", "une petite structure", "notre société", "une mairie"]

ITEM_TEMPLATES = [
    "Créer une API de gestion des {x}", "Application pour gérer les {x}", "Je veux un site pour gérer mes {x}",
    "Gestion des {x}", "Suivi des {x}", "Plateforme de gestion des {x}", "Site web pour lister les {x}",
    "Outil de suivi des {x}", "Base de données {de_x}", "J'ai besoin d'une application pour mes {x}",
    "Développer un logiciel de gestion {de_x}", "Créer un site {de_x}", "CRUD {x}",
    "Faire une appli web pour enregistrer des {x}", "Système d'information pour les {x}", "Catalogue {de_x}",
    "Liste {de_x}", "Tableau de bord des {x}", "site {x}", "Peux-tu me générer une application de gestion des {x} ?",
    "Mettre en place un suivi des {x}", "Application mobile pour suivre mes {x}", "Registre des {x}",
    "Coder une application de gestion des {x}", "Programmer un site pour gérer les {x}",
    "Construire une plateforme de gestion des {x}", "Il me faut un site pour mes {x}", "Faire un site {de_x}",
]
PLACE_TEMPLATES = [
    "Site web pour {p}", "Application de gestion pour {p}", "Créer un site pour {p}", "Logiciel pour {p}",
    "Gestion {de_p}", "Je gère {p} et j'ai besoin d'un site", "API pour {p}", "Système de gestion {de_p}",
    "Plateforme en ligne pour {p}", "Outil numérique pour {p}", "Application mobile pour {p}", "site {de_p}",
    "Il me faut un site pour {p}", "Coder un site pour {p}", "Peux-tu créer un site pour {p} ?",
    "Développer une application pour {p}", "Je veux une application pour {p}",
]
BOTH_TEMPLATES = [
    "Gérer les {x} {de_p}", "Suivi des {x} pour {p}", "Application pour {p} : gestion des {x}",
    "Site {de_p} avec la liste des {x}",
]
ENGLISH_TEMPLATES = [
    "{e} management API", "Build a {e} tracking app", "Web app to manage {e}", "{e} management system",
    "Simple {e} manager", "Create a website for {e}",
]
SHOP_TEMPLATES = ["Boutique {de_x}", "Magasin {de_x}", "Vendre des {x} en ligne", "Site e-commerce {de_x}",
                  "Boutique en ligne {de_x} avec panier"]

# ---------------------------------------------------------------------------
# Jeux
# ---------------------------------------------------------------------------
GAMES = [
    "un jeu vidéo", "un jeu", "des jeux vidéo", "un mini-jeu", "des mini-jeux", "un quiz", "un quiz de culture générale",
    "un QCM", "un jeu de mémoire", "un memory", "un jeu d'arcade", "un puzzle", "un jeu de réflexes",
    "un jeu de plateforme", "un jeu de devinettes", "un jeu en 2D", "un jeu de course", "un jeu d'esquive",
    "un jeu multijoueur", "un jeu en 3D", "un jeu comme Mario", "un clone de Tetris", "un jeu Minecraft", "un Pacman",
    "a video game", "a quiz game", "a memory game", "an arcade game",
]
GAME_TEMPLATES = [
    "Créer {g}", "creer {g}", "Je veux {g}", "Développer {g}", "Faire {g} en ligne", "Programmer {g}",
    "Site avec {g}", "{g} dans le navigateur", "Il me faut {g}", "Coder {g} simple",
    "Peux-tu me faire {g} ?", "Site web pour jouer à {g}", "{g}",
]
GAME_PHRASES = [
    "creer un jeux video", "site de quiz", "site de jeux", "plateforme de mini-jeux", "arcade en ligne",
    "Jeux en ligne avec classement des scores", "Salle d'arcade dans le navigateur", "Quiz en ligne avec score",
    "Jeux de réflexes et de mémoire", "Online games with a leaderboard", "Je veux jouer à un jeu sur mon site",
    "Un jeu pour mes élèves avec des questions", "Petit jeu web amusant",
]

# ---------------------------------------------------------------------------
# Hors périmètre : ce que le système ne sait pas produire
# ---------------------------------------------------------------------------
OUT_OF_SCOPE = [
    # données externes en temps réel
    "une application météo", "un site de prévisions météo", "une appli de météo en temps réel", "une application GPS",
    "un calcul d'itinéraire", "un suivi de la bourse", "une plateforme de trading", "un suivi du bitcoin",
    "une carte interactive", "un traducteur automatique", "une application de traduction",
    # IA générative ou de reconnaissance
    "un chatbot", "un assistant virtuel", "un chatbot comme ChatGPT", "une IA qui génère des images",
    "un système de reconnaissance faciale", "un outil de reconnaissance vocale", "un réseau de neurones profond",
    # streaming et communication en direct
    "une plateforme de streaming vidéo", "un clone de Netflix", "un site comme YouTube",
    "une application de visioconférence", "une messagerie instantanée", "un chat en direct",
    "un lecteur de musique en ligne", "un clone de Spotify",
    # services existants
    "un réseau social", "un clone de Facebook", "une application comme Instagram", "un TikTok", "une copie de WhatsApp",
    "un site comme Uber", "un clone de Twitter",
    # logiciel système ou embarqué
    "un système d'exploitation", "un antivirus", "un compilateur", "un navigateur web", "un pilote de périphérique",
    "un programme Arduino", "un robot", "un firmware embarqué", "un logiciel de bureau",
    # sites de contenu
    "un site vitrine", "un portfolio", "un blog", "un CV en ligne", "une landing page", "une page d'accueil",
    # applications sans données à gérer
    "un moteur de recherche", "un éditeur de photos", "un logiciel de montage vidéo", "une calculatrice",
    "un convertisseur de devises", "un éditeur de texte",
    # anglais
    "a weather app", "a chatbot", "a social network", "a video streaming platform", "a portfolio website", "a blog",
    "an operating system", "a search engine",
]
SCOPE_TEMPLATES = [
    "Créer {t}", "Je veux {t}", "Développer {t}", "Faire {t}", "{t}", "Peux-tu créer {t} ?", "Il me faut {t}",
    "Construire {t} en Python", "Projet : {t}", "Coder {t}", "J'ai besoin {de_t}",
]
SCOPE_PHRASES = [
    "Application météo", "clone de Netflix", "Mon portfolio de développeur", "Blog personnel",
    "Site vitrine pour présenter mon activité", "Chatbot qui répond aux clients", "Afficher la météo de ma ville",
    "Cours de la bourse en direct", "Appels vidéo entre plusieurs personnes", "Écouter de la musique en streaming",
    "Traduire un texte du français vers l'anglais", "Reconnaître un visage sur une photo",
    "Générer des images avec une IA", "Programmer un robot avec Arduino", "Site web statique de présentation",
]

# ---------------------------------------------------------------------------
# Bruit réaliste
# ---------------------------------------------------------------------------
PREFIXES = ["Bonjour, ", "Salut, ", "svp ", "Projet : ", "Idée : ", "Besoin : ", "Hello, ", "Stp, "]
SUFFIXES = [" svp", " simple", " moderne et responsive", " pour une PME", " en Python", " avec une interface web",
            " avec un tableau de bord", " accessible sur mobile", " rapidement", " pour mon projet de fin d'études",
            " en ligne", " merci", " (version mobile aussi)", " facile à utiliser", " pour mon entreprise",
            " dans le navigateur", " pour mes amis", " comme projet"]
VOWELS = "aeiouyhàâéèêëîïôöùûAEIOUYHÀÂÉÈÊÎÔ"


def de(text: str) -> str:
    """« de » avec élision : « de voitures », « d'étudiants », « d'un garage »."""
    return f"d'{text}" if text[0] in VOWELS else f"de {text}"


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def typo(text: str, rng: random.Random) -> str:
    """Faute de frappe sur un mot long : une lettre oubliée ou doublée."""
    words = text.split(" ")
    spots = [i for i, w in enumerate(words) if len(w) >= 7 and w.isalpha()]
    if not spots:
        return text
    i = rng.choice(spots)
    word = words[i]
    k = rng.randrange(2, len(word) - 2)
    words[i] = word[:k] + word[k + 1:] if rng.random() < 0.5 else word[:k] + word[k] + word[k:]
    return " ".join(words)


def noisy(text: str, rng: random.Random) -> str:
    if rng.random() < 0.16:
        text = rng.choice(PREFIXES) + text[0].lower() + text[1:]
    if rng.random() < 0.34 and not text.endswith("?"):
        text += rng.choice(SUFFIXES)
    if rng.random() < 0.30:
        text = strip_accents(text)
    if rng.random() < 0.28:
        text = text.lower()
    if rng.random() < 0.10:
        text = typo(text, rng)
    return text


def key(text: str) -> str:
    return " ".join(strip_accents(text).lower().split())


def subject_sentence(name: str, spec: dict, rng: random.Random, turn: int) -> str:
    """Une demande pour un sujet : le vocabulaire défile, la tournure est tirée au hasard."""
    items, places, english = spec["items"], spec["places"], spec["english"]
    draw = rng.random()
    if draw < 0.10:
        return rng.choice(ENGLISH_TEMPLATES).format(e=english[turn % len(english)])
    if draw < 0.20:  # le sujet géré dans le contexte d'un autre sujet, ou d'un contexte neutre
        others = [p for other, o in CLASSES.items() if other != name for p in o["places"]]
        place = rng.choice(others + NEUTRAL_CONTEXTS * 4)
        x = items[turn % len(items)]
        return rng.choice(BOTH_TEMPLATES).format(x=x, p=place, de_p=de(place))
    if draw < 0.28 and places:
        x, p = items[turn % len(items)], places[turn % len(places)]
        return rng.choice(BOTH_TEMPLATES).format(x=x, p=p, de_p=de(p))
    if draw < 0.36 and "shop_goods" in spec:
        x = spec["shop_goods"][turn % len(spec["shop_goods"])]
        return rng.choice(SHOP_TEMPLATES).format(x=x, de_x=de(x))
    if draw < 0.62 and places:
        p = places[turn % len(places)]
        return rng.choice(PLACE_TEMPLATES).format(p=p, de_p=de(p))
    x = items[turn % len(items)]
    return rng.choice(ITEM_TEMPLATES).format(x=x, de_x=de(x))


def build() -> list[tuple[str, str, str]]:
    """Lignes (texte, classe, source) du dataset, dans un ordre déterministe."""
    rng = random.Random(SEED)
    rows: list[tuple[str, str, str]] = []
    seen: set[str] = set()

    def add(text: str, label: str, source: str) -> bool:
        k = key(text)
        if k in seen:
            return False
        seen.add(k)
        rows.append((text, label, source))
        return True

    with (DATA / "demandes_manuelles.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            add(row["texte"], row["classe"], "manuel")
    # Le jeu de test manuel ne doit jamais se retrouver dans l'entraînement.
    with (DATA / "demandes_test.csv").open(encoding="utf-8", newline="") as handle:
        seen.update(key(row["texte"]) for row in csv.DictReader(handle))

    def fill(label: str, target: int, phrases: list[str], make) -> None:
        for phrase in phrases:
            add(phrase, label, "manuel")
        made = turn = 0
        while made < target and turn < target * 40:
            made += add(noisy(make(turn), rng), label, "genere")
            turn += 1

    for name, spec in CLASSES.items():
        fill(name, PER_CLASS, spec["phrases"], lambda turn, n=name, s=spec: subject_sentence(n, s, rng, turn))
    fill("jeu", PER_SPECIAL, GAME_PHRASES,
         lambda turn: rng.choice(GAME_TEMPLATES).format(g=GAMES[turn % len(GAMES)]))
    fill("hors_perimetre", PER_SPECIAL, SCOPE_PHRASES,
         lambda turn: (lambda t: rng.choice(SCOPE_TEMPLATES).format(t=t, de_t=de(t)))(OUT_OF_SCOPE[turn % len(OUT_OF_SCOPE)]))
    return rows


def write(rows: list[tuple[str, str, str]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["texte", "classe", "source"])
        writer.writerows(rows)


def main() -> int:
    rows = build()
    target = DATA / "demandes.csv"
    if "--verifier" in sys.argv:
        with target.open(encoding="utf-8", newline="") as handle:
            current = [tuple(r) for r in list(csv.reader(handle))[1:]]
        same = current == rows
        print("data/demandes.csv est à jour" if same else "data/demandes.csv diffère de ce que produit le script")
        return 0 if same else 1
    write(rows, target)
    per_class: dict[str, int] = {}
    for _, label, _ in rows:
        per_class[label] = per_class.get(label, 0) + 1
    manual = sum(1 for r in rows if r[2] == "manuel")
    print(f"{target.relative_to(ROOT)} : {len(rows)} demandes, {len(per_class)} classes "
          f"({manual} rédigées à la main, {len(rows) - manual} générées)")
    for label, count in per_class.items():
        print(f"  {label:<16} {count}")
    print("Réévaluer le modèle : python main.py --evaluation-nlp")
    return 0


if __name__ == "__main__":
    sys.exit(main())
