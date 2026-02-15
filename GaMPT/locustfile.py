"""
Load testing: Locust + Faker (random search/sort).
Install: pip install locust Faker
Web UI:  locust -f locustfile.py --host=http://127.0.0.1:8000  → open http://localhost:8089
Headless (result in terminal for screenshot):
  Start server: python manage.py runserver
  Then: locust -f locustfile.py --host=http://127.0.0.1:8000 --headless -u 25 -r 5 -t 45s
"""
from locust import HttpUser, task, between
from faker import Faker

fake = Faker("ru_RU")


class GaMPTLoadUser(HttpUser):
    wait_time = between(0.5, 2.0)

    def on_start(self):
        self.search_query = fake.word()
        self.email = fake.email()
        self.name = fake.first_name()

    @task(4)
    def home(self):
        self.client.get("/")

    @task(3)
    def login_page(self):
        self.client.get("/login/")

    @task(3)
    def catalog(self):
        self.client.get("/customer/catalog/")

    @task(2)
    def catalog_with_search(self):
        self.client.get("/customer/catalog/", params={"search": fake.word()})

    @task(2)
    def catalog_with_filters(self):
        self.client.get("/customer/catalog/", params={"sort": fake.random_element(["name", "price_asc", "price_desc"])})

    @task(1)
    def register_page(self):
        self.client.get("/register/")

    @task(1)
    def faq(self):
        self.client.get("/faq/")
