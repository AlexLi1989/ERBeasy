from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.index, name="index"),
    path("news/", views.news, name="news"),
    path("search/", views.search, name="search"),
    path("how-it-works/", views.how_it_works, name="how_it_works"),
    path("contact/", views.contact, name="contact"),
    path("news/<int:announcement_id>/", views.news_detail, name="news_detail"),
]
