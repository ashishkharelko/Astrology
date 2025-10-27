from django.urls import path,include
from kundali import views

urlpatterns = [
    path('/accounts/',include('accounts.urls')),
    path('chart/', views.input_chart, name='chart'),
    path('details/', views.generate_details, name='details'),
    path('add-place/', views.add_place, name='add_place'),
    path('get-place/<int:place_id>/', views.get_place_details, name='get_place_details'),
    path('panchang/', views.panchang_details, name='panchang_details'),
    path('saved-charts/', views.saved_charts, name='saved_charts'),
    path('saved-chart/<int:chart_id>/', views.view_chart, name='view_chart'),
    path('', views.input_chart, name='input_chart'),
    path('add-place/', views.add_place, name='add_place'),
    path('get-place/<int:place_id>/', views.get_place_details, name='get_place_details'),
    path('pred-chart/<int:chart_id>/predictions/', views.predictions, name='predictions'),
    path('aspect-tables/<int:chart_id>/', views.aspect_tables, name='aspect_tables'),
]