from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from patrimonio.views import (
    pagina_teste,
    equipamentos_api,
    equipamento_detalhe,
    exportar_backup,
    importar_backup,
    exportar_excel,
    exportar_pdf,
)

urlpatterns = [
    path('', pagina_teste),
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('api/equipamentos/', equipamentos_api),
    path('api/equipamentos/<int:id>/', equipamento_detalhe),
    path('api/backup/exportar/', exportar_backup, name='exportar_backup'),
    path('api/backup/importar/', importar_backup, name='importar_backup'),
    path('api/relatorios/excel/', exportar_excel, name='exportar_excel'),
    path('api/relatorios/pdf/', exportar_pdf, name='exportar_pdf'),
]