from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('how-it-works/', views.how_it_works, name='how_it_works'),
    path('events/', views.events, name='events'),
    path('media/', views.media, name='media'),
    path('blog/', views.blog_list, name='blog_list'),
    path('blog/<slug:slug>/', views.blog_detail, name='blog_detail'),
    path('join/', views.join, name='join'),
    path('join/thank-you/', views.join_thanks, name='join_thanks'),
    path('signup/', views.signup, name='signup'),
    path('contact/', views.contact, name='contact'),
    path('privacy/', views.privacy, name='privacy'),
    path('robots.txt', views.robots, name='robots'),
    path('sitemap.xml', views.sitemap, name='sitemap'),
    path('styleguide/', views.styleguide, name='styleguide'),
]
