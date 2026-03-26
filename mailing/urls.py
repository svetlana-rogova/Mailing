from django.urls import path
from .views import (RecipientListView, RecipientCreateView, RecipientDeleteView, RecipientDetailView,
                    RecipientUpdateView, MessageCreateView, MessageDeleteView, MessageDetailView,
                    MessageUpdateView, MessageListView, DispatchCreateView, DispatchDetailView, DispatchUpdateView,
                    DispatchListView, DispatchDeleteView, SendDispatchView, MailingAttemptListView, DispatchDisableView)

app_name = 'mailing'

urlpatterns = [
    path('recipients/', RecipientListView.as_view(), name='recipient_list'),
    path('recipients/update/<int:pk>/', RecipientUpdateView.as_view(), name='recipient_update'),
    path('recipients/detail/<int:pk>/', RecipientDetailView.as_view(), name='recipient_detail'),
    path('recipients/create/', RecipientCreateView.as_view(), name='recipient_create'),
    path('recipients/delete/<int:pk>/', RecipientDeleteView.as_view(), name='recipient_confirm_delete'),
    path('messages/', MessageListView.as_view(), name='message_list'),
    path('messages/update/<int:pk>/', MessageUpdateView.as_view(), name='message_update'),
    path('messages/detail/<int:pk>/', MessageDetailView.as_view(), name='message_detail'),
    path('messages/create/', MessageCreateView.as_view(), name='message_create'),
    path('messages/delete/<int:pk>/', MessageDeleteView.as_view(), name='message_confirm_delete'),
    path('dispatch/', DispatchListView.as_view(), name='dispatch_list'),
    path('dispatch/update/<int:pk>/', DispatchUpdateView.as_view(), name='dispatch_update'),
    path('dispatch/detail/<int:pk>/', DispatchDetailView.as_view(), name='dispatch_detail'),
    path('dispatch/create/', DispatchCreateView.as_view(), name='dispatch_create'),
    path('dispatch/delete/<int:pk>/', DispatchDeleteView.as_view(), name='dispatch_confirm_delete'),
    path('dispatch/send/<int:pk>/', SendDispatchView.as_view(), name='send_dispatch'),
    path('attempts_list/', MailingAttemptListView.as_view(), name='attempts_list'),
    path('disable_dispatch/<int:pk>/', DispatchDisableView.as_view(), name='disable_dispatch'),
]
