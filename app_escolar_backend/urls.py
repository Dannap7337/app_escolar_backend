from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from .views.bootstrap import VersionView
from app_escolar_backend.views import auth
from app_escolar_backend.views import users
from app_escolar_backend.views import maestros
from app_escolar_backend.views import alumnos

urlpatterns = [
    #Panel de administración de Django
    path('panel/', admin.site.urls),
    # Crear Administrador
    path('admin/', users.AdminView.as_view()),
    # Admin data
    path('lista-admins/',users.AdminAll.as_view()),
    #Crear Maestro
    path('maestro/', maestros.MaestrosView.as_view()),
    # Maaestros data
    path('lista-maestros/', maestros.MaestrosAll.as_view()),
    #Crear Alumno
    path('alumno/', alumnos.AlumnosView.as_view()),
    # Alumnos data
    path('lista-alumnos/', alumnos.AlumnosAll.as_view()),
    # Login
    path('login/', auth.CustomAuthToken.as_view()),
    # logout
    path('logout/', auth.Logout.as_view())
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
