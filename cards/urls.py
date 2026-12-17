from django.urls import path
from . import views
app_name = 'cards'
urlpatterns = [
    # PWA: root-scoped service worker + language-aware manifest
    path('sw.js', views.service_worker, name='service_worker'),
    path('manifest.webmanifest', views.pwa_manifest, name='manifest'),
    # Boxes: one Leitner box per learning goal
    path('', views.boxes, name='dashboard'),
    path('box/create/', views.box_create, name='box_create'),
    path('box/<int:pk>/', views.box_detail, name='box_detail'),
    path('box/<int:pk>/settings/', views.box_settings, name='box_settings'),
    path('box/<int:pk>/delete/', views.box_delete, name='box_delete'),
    # Cards
    path('create/', views.card_create, name='create'),
    path('list/', views.card_list, name='list'),
    path('delete/<int:card_id>/', views.card_delete, name='delete'),
    path('card/<int:card_id>/edit/', views.card_edit, name='edit'),
    path('card/<int:card_id>/audio/<str:side>/', views.card_audio_upload,
         name='card_audio_upload'),
    path('card/<int:card_id>/audio/<str:side>/<str:accent>/',
         views.card_audio_upload, name='card_audio_upload_accent'),
    path('reset/', views.reset_cards, name='reset'),
    # Pronunciation (online-first phonetics + local audio)
    path('pronunciation/', views.pronunciation_guide, name='pronunciation_guide'),
    path('pronunciation/fetch/', views.fetch_pronunciations,
         name='fetch_pronunciations'),
    path('pronunciation/audio/<path:path>', views.pronunciation_audio,
         name='pronunciation_audio'),
    path('pronunciation/word/<str:language>/<str:accent>/<str:word>/',
         views.pronunciation_word_audio, name='pronunciation_word_audio'),
    path('pronunciation/lookup/', views.api_word_pronunciation,
         name='api_word_pronunciation'),
    # Language
    path('lang/set/', views.set_lang, name='set_lang'),
    # Admin (staff): full access to all boxes and cards
    path('manage/', views.admin_panel, name='admin_panel'),
    path('manage/move/<int:card_id>/', views.admin_move_card, name='admin_move_card'),
    # APIs
    path('api/due/', views.api_due_cards, name='api_due'),
    path('api/answer/<int:card_id>/', views.api_answer, name='api_answer'),
    path('api/boxes/', views.api_box_data, name='api_boxes'),
]
