from django.urls import include, path
from django.contrib import admin

from app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('robokassa/', include('robokassa.urls')),
    path('pay/<int:order_id>/', views.pay_with_robokassa),
]
