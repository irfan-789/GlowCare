# GlowCare

A colorful skincare storefront with a Django REST backend, sample catalogue, and scikit-learn recommender and customer segmentation.
Cosmetic suggestions only, not medical advice. Checkout is a demo flow and does not process or request real payments.

## Structure
```
config/     Django settings and root URLs
shop/       models, serializers, API views, seed command
ml/         recommender.py (content-based + collaborative + rule fallback), segmentation.py (K-Means), plots.py
data/       products.csv (sample catalogue)
frontend/   index.html (working prototype, currently uses its own in-browser data)
```

## Run locally (Python 3.10+)
```
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations shop
python manage.py migrate
python manage.py seed            # sample products + clearly labelled demo customers/orders
python manage.py createsuperuser # optional, for /admin
python manage.py runserver       # API at http://127.0.0.1:8000/api/
```
Open http://127.0.0.1:8000/ to view the storefront (Django serves the page and its product images). Static report chart: `python -m ml.plots`.

## GitHub Pages preview

The static storefront is published at https://irfan-789.github.io/GlowCare/. The preview includes the product images and browser-based shopping experience. Checkout and its demo QR require the Django backend, so they are not available on GitHub Pages.

PostgreSQL: change `DATABASES` in `config/settings.py` to the postgresql engine and install `psycopg[binary]`.

## API
Auth uses `Authorization: Token <key>`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | /api/auth/register/ | no | `{username,email,password}` returns token |
| POST | /api/auth/login/ | no | `{username,password}` returns token |
| GET | /api/products/?q=&category=&ordering=price\|-price\|rating | no | list/search/filter/sort |
| GET | /api/products/{id}/ | no | detail with rating and review_count |
| POST | /api/recommend/ | optional | profile in, ranked products with reasons out |
| GET/POST | /api/orders/ | yes | history / place order `{items:[{product,quantity}]}` |
| POST | /api/reviews/ | yes | `{product,rating(1-5),comment}` |
| GET/POST | /api/wishlist/ | yes | list / toggle `{product}` |
| GET | /api/analytics/ | no | KPIs, categories, monthly sales, repeat rate, segments, campaigns |

Example:
```
curl -X POST localhost:8000/api/recommend/ -H "Content-Type: application/json" \
 -d '{"age_group":"20-29","skin_type":"Oily","concerns":["Acne"],"category":"Serums","budget_max":40,"preferences":["Vegan"]}'
```

## How the ML works
- Recommender: cosine similarity between a weighted profile vector (skin type 3, concerns 2, category 2, preferences 1)
  and one-hot product vectors, blended with product rating. Over-budget items are down-weighted.
- Collaborative filtering switches on only for a logged-in user with purchase history when at least 30 distinct buyers exist.
  The response `method` field says which path ran.
- If scikit-learn is missing, a rule-based scorer runs and the response says so.
- Segmentation: K-Means (k=4) on orders, total spend and average order value; clusters are named from their centroids.

## Demo and deployment notes
- `seed` replaces the sample catalogue and demo customers, orders, reviews and campaigns. `/api/analytics/` reports `data_source` as sample while they exist.
- The checkout QR is for demonstration only. No UPI address, payment gateway, or real transaction is configured.
- The included Django settings are for local development. Before deployment, configure a private `SECRET_KEY`, set `DEBUG = False`, restrict `ALLOWED_HOSTS` and CORS, and use a production database and server.
