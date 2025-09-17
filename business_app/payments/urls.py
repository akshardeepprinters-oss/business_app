from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    path("", views.payment_management, name="payment_management"),
    path("record/", views.record_payment, name="record_payment"),
    path("record-admin/", views.record_payment_admin, name="record_payment_admin"),
    path("record-admin/", views.new_record_payment, name="record_payment_admin"),
    path("pending/", views.pending_payments_list, name="pending_payments_list"),
    path("approve/<int:payment_id>/", views.approve_payment, name="approve_payment"),
    path("reject/<int:payment_id>/", views.reject_payment, name="reject_payment"),
    path("success/", views.payment_success, name="payment_success"),
    path("api/get-user-jobs/", views.get_user_jobs, name="get_user_jobs"),
    path("api/get-user-payments/", views.get_user_payments, name="get_user_payments"),
    path("recycle-bin/", views.payment_recycle_bin, name="payment_recycle_bin"),
    path("restore/<int:payment_id>/", views.restore_payment, name="restore_payment"),
    path("delete/<int:payment_id>/", views.delete_payment, name="delete_payment"),
    path("edit/<int:payment_id>/", views.edit_payment, name="edit_payment"),
    path("whatsapp/<int:payment_id>/", views.send_whatsapp_payment_message, name="send_whatsapp_payment_message"),
    path("payment-history/<str:customer_id>/", views.customer_payment_history, name="customer_payment_history"),
    path("payment-history-admin/", views.payment_history_admin, name="payment_history_admin"),
]