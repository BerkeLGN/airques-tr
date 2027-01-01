from locust import HttpUser, task, between


class AirQuesUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def view_home(self):
        self.client.get("/")

    @task(1)
    def view_admin_page(self):
        self.client.get("/admin")

    @task(1)
    def unauthorized_stats_check(self):
        with self.client.get("/api/admin/stats", catch_response=True) as res:
            if res.status_code in (401, 403):
                res.success()
            else:
                res.failure(f"Beklenmeyen durum kodu: {res.status_code}")