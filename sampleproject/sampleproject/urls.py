from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from pages import views

urlpatterns = [
    path('', views.new_page, name='new_page'),
    path('page/<int:pk>/', views.page, name='page'),
    path('admin/', admin.site.urls),
    path('froala_editor/', include('froala_editor.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
