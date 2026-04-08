from django.urls import path
from .views import *
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [ 
    # ----------Generic Paths--------------
    path('home',homepg, name='home'),
    path('login',loginpg,name='login'),
    path('logout',logoutpg,name='logout'),
    path('register',registerpg,name='register'),
    path('get-cities/',get_cities,name='get-cities'),
    path("contact_us/", contact_us, name="contact_us"),
    path("contact/", contact, name="contact"),
    path("about_us/", about_us, name="about_us"),
    path("workerprofile/",workerlist,name="workerprofile"),
    path("workerlist/<int:id>/",workerlist,name="workerlist"),

    # -------------Dahsboard Paths-----------------
    path('userdash',customerpg,name='userdash'),
    path('admindash',adminpg,name='admindash'),
    path('workerdash',workerpg,name='workerdash'),
    path('dash_redirect',dashredirect,name='dash_redirect'),
    path("profile_update/",profile_update, name="profile_update"),

    # -------------------------Admin Paths-----------------
    path("admin_users/",admin_userpg, name="admin_userpg"),
    path("approve_worker/<int:id>/",approve_worker,name="approve_worker"),
    path("reject_worker/<int:id>/",reject_worker,name="reject_worker"),
    path("admin_bookingpg/",admin_bookingpg,name="admin_bookingpg"),
    path("adminpayment/",adminpayment,name="adminpayment"),
    path("adminreviews/",adminreviews,name="adminreviews"),
    path("adminenquiries/",adminenquiries,name="adminenquiries"),
    path("adminreply_enquiry/<int:enquiry_id>/",adminreply_enquiry,name="adminreply_enquiry"),

    # ---------------Worker Paths----------------
    path("workerbookings/",workerbookings,name="workerbookings"),
    path("accept_booking/<int:booking_id>/",accept_booking,name="accept_booking"),
    path("reject_booking/<int:booking_id>/",reject_booking,name="reject_booking"),
    path("worker_availability/",worker_availability,name="worker_availability"),
    path("worker_detailsupd/",worker_detailsupd,name="worker_detailsupd"),
    path("workerpayment/",workerpayment,name="workerpayment"),
    path("worker_reviews/", worker_reviews, name="worker_reviews"),

    # ----------------------User Paths--------------------
    path("user_workerdet/",user_workerdet,name="user_workerdet"),
    path("mybookings/",mybookings,name="mybookings"),
    path("userdelete_booking/<int:booking_id>/",userdelete_booking,name="userdelete_booking"),
    path("useredit_booking/<int:booking_id>/",useredit_booking,name="useredit_booking"),
    path("userbooking/<int:worker_id>/",userbooking,name="userbooking"),
    path("payments_page/",make_payments,name="payments_page"),
    path("make_payments/<int:booking_id>/",make_payments,name="make_payments"),
    path("userreviews/",userreviews,name="userreviews"),
    path("submit_review/<int:booking_id>/",submit_review,name="submit_review"),
    path("edit_review/<int:id>/",edit_review,name="edit_review"),
    path("delete_review/<int:id>/",delete_review,name="delete_review"),
    path("worker_list",worker_list,name="worker_list"),
    
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)