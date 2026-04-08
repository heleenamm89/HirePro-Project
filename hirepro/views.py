from django.shortcuts import render,redirect,get_object_or_404
from django.http import JsonResponse
from django.http import HttpResponse
from django.contrib.auth import authenticate,login,logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import *
from .models import User
from .models import *
import uuid
from django.core.mail import send_mail
from django.conf import settings
from rest_framework.response import Response
from django.db.models import Q
import re
from django.db.models import Avg, Count
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.timezone import now
from datetime import date, time,timedelta
from django.db.models import Sum, Count
from django.utils import timezone
from datetime import datetime
from django.utils.timezone import now
from django.core.mail import send_mail

User = get_user_model()


# Create your views here.

@login_required
def logoutpg(request):
    logout(request)
    return redirect(homepg)

def homepg(request):
    skills = Skill.objects.annotate(
        worker_count=Count("workerdetails")
    )
    cities = City.objects.all()
    featured_workers = WorkerDetails.objects.select_related(
        "worker",
        "skill"
    ).filter(
        verified=True
    )[:4]

    workers_data = []
    for worker in featured_workers:
        rating = Review.objects.filter(
            worker=worker.worker
        ).aggregate(avg=Avg("rating"))["avg"] or 0

        charge = WorkerCharges.objects.filter(
            worker=worker.worker
        ).first()

        profile = UserDetails.objects.filter(
            user=worker.worker
        ).first()

        workers_data.append({

            "worker": worker.worker,
            "skill": worker.skill.skill_name if worker.skill else "",
            "experience": worker.experience_years,
            "rating": round(rating, 1),
            "charge": charge.per_visit_charge if charge else 0,
            "profile_pic": profile.profile_pic if profile else None

        })

    skill_query = request.GET.get("skill")
    city_query = request.GET.get("city")

    if skill_query or city_query:
        query_string = ""

        if skill_query:
            query_string += f"skill={skill_query}&"

        if city_query:
            query_string += f"city={city_query}"

        return redirect(f"/workers/?{query_string}")

    latest_reviews = Review.objects.select_related(
        "customer",
        "worker",
        "booking"
    ).order_by("-created_at")[:6]

    reviews_data = []

    for review in latest_reviews:

        profile = UserDetails.objects.filter(
            user=review.customer
        ).first()

        reviews_data.append({

            "customer_name": review.customer.first_name,
            "worker_name": review.worker.first_name,
            "rating": review.rating,
            "feedback": review.feedback,
            "profile_pic": profile.profile_pic if profile else None

        })

    context = {

        "skills": skills,
        "cities": cities,
        "featured_workers": workers_data,
        "reviews_data":reviews_data
    }

    return render(request, "home.html", context)



def workerlist(request, id=None):

    skill = request.GET.get("skill")
    city = request.GET.get("city")

    workers = User.objects.filter(
        role="worker"
    ).select_related(
        "workerdetails__skill",
        "userdetails__city"
    )


    # ================= CASE 1: OPEN SINGLE WORKER PROFILE =================

    if id:

        workers = workers.filter(id=id)


    # ================= CASE 2: FILTER BY SKILL =================

    elif skill:

        workers = workers.filter(
            workerdetails__skill__id=skill
        )


    # ================= CASE 3: FILTER BY CITY =================

    if city:

        workers = workers.filter(
            userdetails__city__id=city
        )


    workerlist = []

    for worker in workers:

        avg_rating = Review.objects.filter(
            worker=worker
        ).aggregate(avg=models.Avg("rating"))["avg"] or 0


        workerlist.append({

            "worker": worker,
            "details": getattr(worker, "workerdetails", None),
            "user_details": getattr(worker, "userdetails", None),
            "rating": round(avg_rating, 1),
            "charges": WorkerCharges.objects.filter(worker=worker).first(),

        })


    return render(
        request,
        "workerdetpg.html",
        {"workerlist": workerlist}
    )




def adminpg(request):

    today = now().date()
    total_workers = WorkerDetails.objects.filter(verified=True).count()
    total_worker_bookings = Booking.objects.exclude(
        status__in=["cancelled", "rejected"]
    ).count()

    total_customers = User.objects.filter(role='customer').count()
    total_customer_bookings = Booking.objects.count()

    workers_today = WorkerAvailability.objects.filter(
    date=today,
    is_available=True
    ).values('worker').distinct().count()

    worker_bookings_today = Booking.objects.filter(
        created_at__date=today
    ).exclude(status__in=["cancelled", "rejected"]).count()

    customers_today = User.objects.filter(
        role='customer',
        date_joined__date=today
    ).count()

    customer_bookings_today = Booking.objects.filter(
        created_at__date=today
    ).count()

    context = {
        "total_workers": total_workers,
        "total_worker_bookings": total_worker_bookings,
        "total_customers": total_customers,
        "total_customer_bookings": total_customer_bookings,
        "workers_today": workers_today,
        "worker_bookings_today": worker_bookings_today,
        "customers_today": customers_today,
        "customer_bookings_today": customer_bookings_today,
    }

    return render(request,"admindash.html",context)


def customerpg(request):
    cities = City.objects.all()
    return render(request,'userdash.html',{"cities":cities})

def dashredirect(request):
     if request.user.is_authenticated:

        if request.user.role == "admin":
            return redirect(adminpg)

        elif request.user.role == "worker":
            return redirect(workerpg)
        else:
            return redirect(customerpg)

def loginpg(request):
    if request.method == "POST":
        usern = request.POST.get('username')
        passw = request.POST.get('password')
        user = authenticate(username=usern,password=passw)
        if user:

            login(request, user)

            role = user.role

            if role == "admin":
                return redirect(adminpg)
            elif role == "customer":
                return redirect(customerpg)
            else:
                return redirect(workerpg)
        else:       
            print('Invalid Credentials')
            messages.error(request,'invalid credentials')

    return render(request,'loginpage.html')


def registerpg(request):
            
    states = State.objects.all()
    cities = City.objects.all()
    skills = Skill.objects.all()

    if request.method == "POST":

        username = request.POST.get("username")

        if User.objects.filter(username=username).exists():
            messages.error(request,"Username already exists")
            return redirect(registerpg)

        first_name = request.POST.get("first_name")
        if not re.match(r'^[A-Za-z ]+$', first_name):
            messages.error(request, "First Name should contain only letters")
            return redirect(registerpg)

        last_name = request.POST.get("last_name")
        if not re.match(r'^[A-Za-z ]+$', last_name):
            messages.error(request, "Last Name should contain only letters")
            return redirect(registerpg)

        email = request.POST.get("email")
        if User.objects.filter(email=email).exists():
            messages.error(request,"Email already registered")
            return redirect(registerpg)

        role = request.POST.get("role").strip().lower()
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")
        
        if len(password) < 8:
            messages.error(request,"Password must be at least 8 characters")
            return redirect(registerpg)

        if password != confirm_password:
            messages.error(request,"Passwords do not match!!!")
            return redirect(registerpg)

        user = User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=password,
            role=role
        )
                
        phone = request.POST.get("phone")
        address = request.POST.get("address")
        city_id = request.POST.get("city")
        state_id = request.POST.get("state")
        pincode = request.POST.get("pincode")
        profile_pic = request.FILES.get("profile_pic")  
        
        if not re.match(r'^[0-9]{10}$',phone):
            messages.error(request,"Phone number must be 10 digits")
            return redirect(registerpg)

        if UserDetails.objects.filter(phone=phone).exists():
            messages.error(request,"Phone number already registered")
            return redirect(registerpg)


        if not re.match(r'^[0-9]{6}$',pincode):
            messages.error(request,"Pincode must be 6 digits")
            return redirect(registerpg)

        state = State.objects.get(id=state_id)
        city = City.objects.get(id=city_id)

        UserDetails.objects.create(

            user=user,
            profile_pic=profile_pic,
            phone=int(phone),
            address=address,
            city=city,
            state=state,
            pincode=int(pincode)

        )
        
        experience_years = request.POST.get("experience_years")
        about_worker = request.POST.get("about_worker")
        id_proof = request.FILES.get("id_proof")
        licence = request.FILES.get("licence")

        if role == "worker":
            skill_id = request.POST.get("skill")

            if not skill_id:
                messages.error(request, "Skill is required for workers")
                return redirect(registerpg)

            skill = Skill.objects.get(id=skill_id)

            WorkerDetails.objects.create(
                worker=user,
                skill=skill,
                experience_years=int(experience_years),
                about_worker=about_worker,
                id_proof=id_proof,
                licence=licence
            )
        messages.success(request,'Registration Successfull!!!') 
        return redirect(loginpg)
      
    context = {
        "states":states,
        "cities":cities,
        "skills":skills
    }
    return render(request,"registerpage.html",context)


def get_cities(request):

    state_id = request.GET.get('state_id')
    cities = City.objects.filter(state_id=state_id).values('id','city')
    return JsonResponse({'cities':list(cities)})


@login_required
def profile_update(request):

    user = request.user
    user_details = UserDetails.objects.get(user=user)
    worker_details = None

    if user.role == "worker":
        worker_details = WorkerDetails.objects.get(worker=user)
    
    states = State.objects.all()

    if user_details.state:
        cities = City.objects.filter(state=user_details.state)
    else:
        cities = City.objects.none()

    if request.method == "POST":
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")
        user.save()

        user_details.phone = request.POST.get("phone")
        user_details.address = request.POST.get("address")
        state_id = request.POST.get("state")
        city_id = request.POST.get("city")

        if state_id:
            user_details.state = State.objects.get(id=state_id)

        if city_id:
            user_details.city = City.objects.get(id=city_id)

        user_details.pincode = request.POST.get("pincode")

        if request.FILES.get("profile_pic"):
            user_details.profile_pic = request.FILES.get("profile_pic")

        user_details.save()

        if worker_details:
            worker_details.experience_years = request.POST.get("experience_years")
            worker_details.about_worker = request.POST.get("about_worker")

            skill_id = request.POST.get("skill")
            if skill_id:
                worker_details.skill = Skill.objects.get(id=skill_id)

            worker_details.save()

        messages.success(request, "Profile updated successfully ✅")

        return redirect("profile_update")

    context = {
        "user": user,
        "user_details": user_details,
        "worker_details": worker_details,
        "states": states,
        "cities": cities
    }

    return render(request, "profile_update.html", context)


@staff_member_required
def admin_userpg(request):

    role_filter = request.GET.get("role")
    search_query = request.GET.get("search")

    if role_filter:
        users = User.objects.filter(role=role_filter)
    else:
        users = User.objects.all()

    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    worker_details = WorkerDetails.objects.select_related("worker")

    context = {
        "users": users,
        "worker_details": worker_details,
        "role_filter": role_filter,
        "search_query": search_query
    }

    return render(request, "adminuserpg.html", context)

@staff_member_required
def approve_worker(request, id):

    if request.method == "POST":

        worker = WorkerDetails.objects.get(worker=id)
        worker.verified = True
        worker.save()

    return redirect("admin_userpg")


@staff_member_required
def reject_worker(request, id):

    if request.method == "POST":

        worker = WorkerDetails.objects.get(worker=id)
        worker.verified = False
        worker.save()

    return redirect("admin_userpg")

@staff_member_required
def admin_bookingpg(request):

    today = now().date()
    max_date = today + timedelta(days=7)

    bookings = Booking.objects.select_related(
        "worker",
        "customer",
        "skill"
    ).all().order_by("-booking_date")

    workers = User.objects.filter(role="worker")
    customers = User.objects.filter(role="customer")

    date_filter = request.GET.get("date")
    worker_filter = request.GET.get("worker")
    customer_filter = request.GET.get("customer")
    status_filter = request.GET.get("status")
    period_filter = request.GET.get("period")

    today = now().date()

    if period_filter == "today":
        bookings = bookings.filter(booking_date=today)

    elif period_filter == "week":
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        bookings = bookings.filter(
            booking_date__range=[week_start, week_end]
        )

    elif date_filter:
        bookings = bookings.filter(
            booking_date=date_filter
        )

    if worker_filter:
        bookings = bookings.filter(worker_id=worker_filter)

    if customer_filter:
        bookings = bookings.filter(customer_id=customer_filter)

    if status_filter:
        bookings = bookings.filter(status=status_filter)

    context = {

        "bookings": bookings,
        "workers": workers,
        "customers": customers,
        "today": today,
        "max_date": max_date,
    }

    return render(request, "adminbookdetpg.html",context)


def adminpayment(request):

    selected_date = request.GET.get("date")
    status_filter = request.GET.get("status")

    payments = Payments.objects.select_related(
        "booking__customer",
        "booking__worker"
    ).order_by("-payment_date")

    if selected_date:
        payments = payments.filter(payment_date__date=selected_date)

    if status_filter and status_filter != "All":
        payments = payments.filter(payment_status=status_filter)

    total_payments = payments.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    completed_amount = payments.filter(
        payment_status="paid"
    ).aggregate(total=Sum("amount"))["total"] or 0

    pending_amount = payments.filter(
        payment_status="not_required"
    ).aggregate(total=Sum("amount"))["total"] or 0

    context = {

        "payments": payments,
        "total_payments": total_payments,
        "completed_amount": completed_amount,
        "pending_amount": pending_amount,
        "selected_date": selected_date,
        "status_filter": status_filter,

    }

    return render(request,"adminpaymentpg.html", context)

def adminreviews(request):

    selected_date = request.GET.get("date")
    rating_filter = request.GET.get("rating")
    worker_filter = request.GET.get("worker")
    search_query = request.GET.get("search")

    reviews = Review.objects.select_related(
        "customer",
        "worker",
        "booking"
    ).order_by("-created_at")

    if selected_date:
        reviews = reviews.filter(created_at__date=selected_date)

    if rating_filter and rating_filter != "All":
        reviews = reviews.filter(rating=rating_filter)

    if worker_filter and worker_filter != "All":
        reviews = reviews.filter(worker_id=worker_filter)

    if search_query:
        reviews = reviews.filter(
            customer__username__icontains=search_query
        )

    total_reviews = Review.objects.count()
    avg_rating = Review.objects.aggregate(
        Avg("rating")
    )["rating__avg"] or 0

    today_reviews = Review.objects.filter(
        created_at__date=now().date()
    ).count()

    low_ratings = Review.objects.filter(
        rating__lte=2
    ).count()

    workers = User.objects.filter(role="worker")

    context = {

        "reviews": reviews,
        "workers": workers,
        "total_reviews": total_reviews,
        "avg_rating": round(avg_rating, 1),
        "today_reviews": today_reviews,
        "low_ratings": low_ratings,
        "selected_date": selected_date,
        "rating_filter": rating_filter,
        "worker_filter": worker_filter,
        "search_query": search_query,
    }

    return render(request,"adminreviewspg.html",context)

def adminenquiries(request):

    date_filter = request.GET.get("date")
    status_filter = request.GET.get("status")
    enquiries = Enquiry.objects.select_related("user").order_by("-created_at")

    if date_filter:
        enquiries = enquiries.filter(
            created_at__date=date_filter
        )

    if status_filter and status_filter != "All":
        enquiries = enquiries.filter(status=status_filter)

    total_enquiries = enquiries.count()
    today_enquiries = enquiries.filter(
        created_at__date=now().date()
    ).count()

    pending_enquiries = enquiries.filter(
        status="pending"
    ).count()

    replied_enquiries = enquiries.filter(
        status="replied"
    ).count()

    context = {

        "enquiries": enquiries,
        "total_enquiries": total_enquiries,
        "today_enquiries": today_enquiries,
        "pending_enquiries": pending_enquiries,
        "replied_enquiries": replied_enquiries,
        "date_filter": date_filter,
        "status_filter": status_filter,
    }

    return render(request,"adminenquiriespg.html",context)


def adminreply_enquiry(request, enquiry_id):

    enquiry = get_object_or_404(
        Enquiry,
        id=enquiry_id
    )

    if request.method == "POST":

        reply = request.POST.get("reply")
        enquiry.admin_reply = reply
        enquiry.status = "replied"
        enquiry.replied_at = now()
        enquiry.save()

    return redirect("adminenquiries")

def contact(request):

    if request.method == "POST":
        username = request.POST.get("name")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        if not subject or not message:
            messages.error(request, "Please fill all fields.")
            return redirect("contact")

        Enquiry.objects.create(
            user=username,
            subject=subject,
            message=message,
            status="pending"
        )

        messages.success(request, "Your enquiry has been sent successfully!")
        return redirect("contact")

    return render(request, "contactuspg.html")

@login_required
def contact_us(request):

    if request.method == "POST":
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        if not subject or not message:
            messages.error(request, "Please fill all fields.")
            return redirect("contact_us")

        Enquiry.objects.create(
            user=request.user,
            subject=subject,
            message=message,
            status="pending"
        )

        messages.success(request, "Your enquiry has been sent successfully!")
        return redirect("contact_us")

    return render(request, "contactuspg.html")


def about_us(request):

    context = {
        "company_name": "HirePro",
        "founded_year": 2024,
        "owner_name": "Eva Jayan",
        "description": "HirePro is a smart freelance and workforce hiring platform that connects skilled workers with customers who need reliable services.",
    }
    return render(request, "aboutuspg.html", context)


# ------------------------Worker Functions----------------------------------------------------

@login_required
def workerpg(request):

    worker = request.user

    # ================= JOB COUNTS =================

    active_jobs = Booking.objects.filter(
        worker=worker,
        status="accepted"
    ).count()


    completed_jobs = Booking.objects.filter(
        worker=worker,
        status="completed"
    ).count()


    pending_jobs = Booking.objects.filter(
        worker=worker,
        status="pending"
    ).count()

    print(active_jobs)
    print(completed_jobs)
    print(pending_jobs)

    # ================= TOTAL EARNINGS =================

    total_earnings = Payments.objects.filter(
        booking__worker=worker,
        payment_status="paid"
    ).aggregate(total=Sum("amount"))["total"] or 0


    # ================= UPCOMING JOBS =================

    works = Booking.objects.filter(
        worker=worker,
        status="accepted",
        booking_date__gte=timezone.now().date()
    ).order_by("booking_date")[:5]


    # ================= RATINGS =================

    average_rating = Review.objects.filter(
        worker=worker
    ).aggregate(avg=Avg("rating"))["avg"] or 0


    total_reviews = Review.objects.filter(
        worker=worker
    ).count()


    # ================= MONTHLY EARNINGS GRAPH =================

    monthly_earnings = []

    current_year = timezone.now().year

    for month in range(1, 13):

        earning = Payments.objects.filter(
            booking__worker=worker,
            payment_status="paid",
            payment_date__month=month,
            payment_date__year=current_year
        ).aggregate(total=Sum("amount"))["total"] or 0

        monthly_earnings.append(float(earning))


    print("DEBUG monthly earnings:", monthly_earnings)
    print("DEBUG rating:", average_rating)


    context = {

        "active_jobs": active_jobs,
        "completed_jobs": completed_jobs,
        "pending_jobs": pending_jobs,
        "total_earnings": total_earnings,
        "works": works,
        "average_rating": round(average_rating, 1),
        "total_reviews": total_reviews,
        "monthly_earnings": monthly_earnings,

    }

    return render(request, "workerdash.html", context)



def workerbookings(request):

    worker = request.user
    today = now().date()
    next_week = today + timedelta(days=7)

    todays_bookings = Booking.objects.filter(
        worker=worker,
        booking_date=today
    )

    upcoming_bookings = Booking.objects.filter(
        worker=worker,
        booking_date__gt=today,
        booking_date__lte=next_week
    )

    booking_history = Booking.objects.filter(
        worker=worker,
        booking_date__lt=today
    )

    pending_requests = Booking.objects.filter(
        worker=worker,
        status="pending"
    ).count()

    context = {

        "todays_bookings": todays_bookings,
        "upcoming_bookings": upcoming_bookings,
        "booking_history": booking_history,
        "pending_requests": pending_requests,
        "today_count": todays_bookings.count(),
        "week_count": upcoming_bookings.count(),
        "history_count": booking_history.count(),
    }

    return render(request,"workerbookpg.html", context)


def accept_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id
    )

    booking.status = "accepted"
    booking.save()

    worker_charge = WorkerCharges.objects.filter(
        worker=booking.worker,
        skill=booking.skill
    ).first()

    amount = worker_charge.per_visit_charge if worker_charge else 0
    totamt = worker_charge.per_visit_charge + (amount* Decimal("0.05")) if worker_charge else 0

    payment, created = Payments.objects.get_or_create(

        booking=booking,
        defaults={

            "transaction_id": str(uuid.uuid4())[:12],
            "amount": amount,
            "payment_status": "Pending",
            "payment_method": "Not Selected",
            "tax": (amount * Decimal("0.05")),
            "total_amount": totamt
        }
    )

    send_mail(

        subject="Booking Confirmed",
        message=f"""
                Hello {booking.customer.username},
                Your booking with {booking.worker.username} has been ACCEPTED.
                Service charge: ₹{amount}
                Please complete payment within 24 hours to confirm your service.
                Otherwise booking will be auto-cancelled.""",
        from_email="admin@hirepro.com",
        recipient_list=[booking.customer.email],
        fail_silently=True
    )

    return redirect("workerbookings")

def reject_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id
    )

    booking.status = "rejected"
    booking.save()

    send_mail(
        subject="Booking Rejected",
        message=f"""
                Hello {booking.customer.username},
                Your booking request with {booking.worker.username} was rejected.
                Please try booking another worker.""",
        from_email="admin@hirepro.com",
        recipient_list=[booking.customer.email]
    )

    return redirect("workerbookings")


def autocancel_bookings():

    expired_time = now() - timedelta(hours=24)
    unpaid_bookings = Booking.objects.filter(
        status="accepted",
        created_at__lte=expired_time
    )

    for booking in unpaid_bookings:

        payment_exists = Payments.objects.filter(
            booking=booking,
            payment_status="Completed"
        ).exists()

        if not payment_exists:

            booking.status = "cancelled"
            booking.save()
            send_mail(
                subject="Booking Cancelled",
                message=f"""
                        Hello {booking.customer.username},
                        Your booking was cancelled because
                        payment was not completed within 24 hours.
                        """,
                from_email="admin@hirepro.com",
                recipient_list=[booking.customer.email]
            )


@login_required
def worker_availability(request):

    today = date.today()
    next_7_days = []
    for i in range(7):

        day = today + timedelta(days=i)
        availability_qs = WorkerAvailability.objects.filter(
            worker=request.user,
            date=day
        )

        is_off = availability_qs.filter(is_available=False).exists()
        next_7_days.append({

            "date": day,
            "slots": availability_qs.filter(is_available=True),
            "is_off": is_off
    })

    if request.method == "POST":
        for item in next_7_days:
            day = item["date"]
            day_str = day.strftime("%Y-%m-%d")
            status = request.POST.get(f"status_{day_str}")
            start_times = request.POST.getlist(f"start_{day_str}")
            end_times = request.POST.getlist(f"end_{day_str}")

            WorkerAvailability.objects.filter(

                worker=request.user,
                date=day

            ).delete()

            if status == "off":
                WorkerAvailability.objects.create(
                    worker=request.user,
                    date=day,
                    is_available=False
                )

            else:

                for start, end in zip(
                    start_times,
                    end_times
                ):
                    if start and end:
                        WorkerAvailability.objects.create(
                            worker=request.user,
                            date=day,
                            start_time=start,
                            end_time=end,
                            is_available=True
                        )

        return redirect(worker_availability)

    return render(request,"workeravailabilitypg.html",{"next_7_days": next_7_days})


@login_required
def worker_detailsupd(request):

    worker_details, created = WorkerDetails.objects.get_or_create(
        worker=request.user
    )

    skills = Skill.objects.all()
    worker_charge = WorkerCharges.objects.filter(
        worker=request.user
    ).first()

    if request.method == "POST":

        skill_id = request.POST.get("skill")
        experience = request.POST.get("experience")
        about_worker = request.POST.get("about_worker")
        per_hr_charge = request.POST.get("per_hr_charge")
        per_visit_charge = request.POST.get("per_visit_charge")

        if skill_id:
            selected_skill = Skill.objects.get(id=skill_id)
            worker_details.skill = selected_skill
            charge_obj, created = WorkerCharges.objects.get_or_create(

                worker=request.user,
                skill=selected_skill,
                defaults={
                    "per_hr_charge": per_hr_charge or 0,
                    "per_visit_charge": per_visit_charge or 0
                }
            )

            if not created:
                if per_hr_charge:
                    charge_obj.per_hr_charge = per_hr_charge
                if per_visit_charge:
                    charge_obj.per_visit_charge = per_visit_charge
                charge_obj.save()

        if experience:
            worker_details.experience_years = experience

        if about_worker:
            worker_details.about_worker = about_worker

        if request.FILES.get("id_proof"):
            worker_details.id_proof = request.FILES.get("id_proof")

        if request.FILES.get("licence"):
            worker_details.licence = request.FILES.get("licence")

        worker_details.save()
        return redirect("worker_detailsupd")

    context = {

        "worker_details": worker_details,
        "skills": skills,
        "worker_charge": worker_charge

    }
    return render(request, "workerdetupdatepg.html", context)



@login_required
def workerpayment(request):

    worker = request.user
    completed_bookings = Booking.objects.filter(
        worker=worker,
        status="completed"
    )

    upcoming_bookings = Booking.objects.filter(
        worker=worker,
        status="accepted"
    )

    payments = Payments.objects.filter(
        booking__worker=worker
    ).order_by("-payment_date")


    total_received = payments.filter(
        payment_status="paid"
    ).aggregate(

        total=Sum("amount")
    )["total"] or 0

    pending_amount = payments.filter(
        payment_status="Pending"
    ).aggregate(

        total=Sum("amount")

    )["total"] or 0

    completed_jobs_count = completed_bookings.count()
    upcoming_jobs_count = upcoming_bookings.count()

    context = {

        "payments": payments,
        "total_received": total_received,
        "pending_amount": pending_amount,
        "completed_jobs_count": completed_jobs_count,
        "upcoming_jobs_count": upcoming_jobs_count,

    }

    return render(request,"workerpaymentpg.html",context)



from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count

@login_required
def worker_reviews(request):

    worker = request.user

    reviews = Review.objects.filter(worker=worker)\
        .select_related('customer', 'booking', 'booking__skill')\
        .order_by('-created_at')


    # Rating summary calculations (dynamic)
    rating_summary = reviews.aggregate(
        avg_rating=Avg('rating'),
        total_reviews=Count('id')
    )


    avg_rating = round(rating_summary['avg_rating'], 1) if rating_summary['avg_rating'] else 0
    total_reviews = rating_summary['total_reviews']


    # Star distribution
    five_star = reviews.filter(rating=5).count()
    four_star = reviews.filter(rating=4).count()
    three_star = reviews.filter(rating=3).count()
    two_star = reviews.filter(rating=2).count()
    one_star = reviews.filter(rating=1).count()


    context = {

        'reviews': reviews,
        'avg_rating': avg_rating,
        'total_reviews': total_reviews,
        'five_star': five_star,
        'four_star': four_star,
        'three_star': three_star,
        'two_star': two_star,
        'one_star': one_star,
    }

    return render(request, 'worker_reviewspg.html', context)


# ------------------------User Functions----------------------------------------------------

@login_required
def user_dashboard(request):

    cities = City.objects.all()

    recent_bookings = Booking.objects.filter(
        customer=request.user
    ).select_related("worker").order_by("-created_at")[:5]

    pending_payments = Payments.objects.filter(
        booking__customer=request.user,
        payment_status="pending"
    ).select_related("booking__worker")[:5]

    recent_reviews = Review.objects.filter(
        customer=request.user
    ).select_related("worker").order_by("-created_at")[:5]

    activities = []

    for booking in recent_bookings:
        if booking.status == "accepted":
            activities.append(
                f"✅ {booking.worker.username} confirmed your booking on {booking.booking_date}"
            )

    for payment in pending_payments:
        activities.append(
            f"💰 Payment pending for {payment.booking.worker.username}"
        )

    for review in recent_reviews:
        activities.append(
            f"⭐ Review submitted for {review.worker.username}"
        )

    context = {
        "activities": activities,
        "cities": cities
    }

    return render(request, "userdash.html", context)


@login_required
def worker_list(request):

    skill = request.GET.get("skill")
    city = request.GET.get("city")

    workers = User.objects.filter(
        role="worker"
    ).select_related(
        "workerdetails__skill",
        "userdetails__city"
    )

    print("Skill:", skill)
    print("City:", city)


    if skill and city:

        workers = workers.filter(
            workerdetails__skill__skill_name__iexact=skill,
            userdetails__city__city__iexact=city
        )


    elif skill:

        workers = workers.filter(
            workerdetails__skill__skill_name__iexact=skill
        )


    elif city:

        workers = workers.filter(
            userdetails__city__city__iexact=city
        )


    worker_list = []

    for worker in workers:

        worker_list.append({
            "worker": worker,
            "details": getattr(worker, "workerdetails", None),
            "user_details": getattr(worker, "userdetails", None),
            "rating": WorkerRating.objects.filter(worker=worker).first(),
            "charges": WorkerCharges.objects.filter(worker=worker).first(),
        })

    return render(
        request,
        "user_workerdetpg.html",
        {"worker_list": worker_list}
    )


@login_required
def user_workerdet(request):

    workers = User.objects.filter(role='worker')\
        .select_related('workerdetails', 'userdetails')\
        .prefetch_related('workercharges_set')
    worker_list = []

    for worker in workers:

        details = getattr(worker, 'workerdetails', None)
        user_details = getattr(worker, 'userdetails', None)
        rating = Review.objects.filter(worker=worker).first()
        charges = WorkerCharges.objects.filter(worker=worker).first()
        worker_list.append({
            'worker': worker,
            'details': details,
            'user_details': user_details,
            'rating': rating,
            'charges': charges,
        })

    context = {
        'worker_list': worker_list
    }
    return render(request, 'user_workerdetpg.html', context)


# ------------------------User Bookings----------------------------------------------------

@login_required
def userbooking(request, worker_id):

    worker = get_object_or_404(
        User,
        id=worker_id,
        role='worker'
    )
    worker_details = WorkerDetails.objects.filter(
        worker=worker
    ).first()
    user_details = UserDetails.objects.filter(
        user=worker
    ).first()

    charges = WorkerCharges.objects.filter(worker=worker).first()

    today = timezone.localdate()
    current_time = timezone.localtime().time()
    next_7_days = []
    for i in range(7):
        check_date = today + timedelta(days=i)
        if check_date == today and current_time >= time(17, 0):
            continue

        availability_exists = WorkerAvailability.objects.filter(
            worker=worker,
            date=check_date,
            is_available=True
        ).exists()

        if availability_exists:
            next_7_days.append(check_date)

    selected_date = request.GET.get("date")
    edit_booking_id = request.GET.get("edit")
    edit_booking_obj = None

    if edit_booking_id:

        edit_booking_obj = Booking.objects.filter(
            id=edit_booking_id,
            customer=request.user
        ).first()

    available_slots = []

    if selected_date:
        try:
            selected_date = datetime.strptime(
                selected_date,
                "%Y-%m-%d"
            ).date()
        except ValueError:
            selected_date = None

    if selected_date:
        worker_slots = WorkerAvailability.objects.filter(
            worker=worker,
            date=selected_date,
            is_available=True
        )
        booked_slots = Booking.objects.filter(
            worker=worker,
            booking_date=selected_date,
            status__in=["pending", "accepted"]
        )

        if edit_booking_obj:
            booked_slots = booked_slots.exclude(
                id=edit_booking_obj.id
            )

        booked_slots = booked_slots.values_list(
            "booking_time",
            flat=True
        )
        available_slots = worker_slots.exclude(
            start_time__in=booked_slots
        )

    if request.method == "POST":

        booking_date = request.POST.get("booking_date")
        booking_time = request.POST.get("booking_time")

        if not booking_time:

            messages.error(
                request,
                "Please select a slot before confirming booking."
            )
            return redirect(
                f"{request.path}?date={booking_date}"
            )
        try:
            booking_time = datetime.strptime(
                booking_time,
                "%H:%M"
            ).time()
        except ValueError:

            messages.error(
                request,
                "Invalid slot selected."
            )

            return redirect(
                f"{request.path}?date={booking_date}"
            )

        slot_already_taken = Booking.objects.filter(
            worker=worker,
            booking_date=booking_date,
            booking_time=booking_time,
            status__in=["pending", "accepted"]
        )

        if edit_booking_obj:

            slot_already_taken = slot_already_taken.exclude(
                id=edit_booking_obj.id
            )

        if slot_already_taken.exists():

            messages.error(
                request,
                "Slot already booked."
            )
            return redirect(
                f"{request.path}?date={booking_date}"
            )


        if edit_booking_obj:

            old_date = edit_booking_obj.booking_date
            old_time = edit_booking_obj.booking_time
            edit_booking_obj.booking_date = booking_date
            edit_booking_obj.booking_time = booking_time
            edit_booking_obj.address = request.POST.get("address")
            edit_booking_obj.phone = request.POST.get("phone")
            edit_booking_obj.suggestion = request.POST.get("suggestion")

            if str(old_date) != booking_date or old_time != booking_time:
                edit_booking_obj.status = "pending"

                try:
                    edit_booking_obj.payment.delete()
                except:
                    pass

                send_mail(
                    subject="Booking Update Requires Confirmation",
                    message=f"""
                            Hello {worker.username},
                            Booking slot has been updated by customer.
                            Please confirm again.
                            Date: {booking_date}
                            Time: {booking_time}
                            """,
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[worker.email],
                    fail_silently=True
                )

            edit_booking_obj.save()

            send_mail(
                subject="HirePro Booking Updated",
                message=f"""
                        Hello {request.user.username},
                        Your booking has been updated successfully.
                        Worker: {worker.username}
                        New Date: {booking_date}
                        New Time: {booking_time}
                        Status reset to Pending for worker confirmation.
                        Thank you for using HirePro.
                        """,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[request.user.email],
                fail_silently=True
            )

            messages.success(
                request,
                "Booking updated successfully. Waiting for worker confirmation."
            )

        else:

            Booking.objects.create(

                customer=request.user,
                worker=worker,
                skill=worker_details.skill
                if worker_details else None,
                booking_date=booking_date,
                booking_time=booking_time,
                address=request.POST.get("address"),
                phone=request.POST.get("phone"),
                suggestion=request.POST.get("suggestion"),
                status="pending"
            )

            messages.success(request,"Booking created successfully.")
        return redirect("mybookings")

    context = {

        "worker": worker,
        "worker_details": worker_details,
        "charges":charges,
        "user_details": user_details,
        "next_7_days": next_7_days,
        "selected_date": selected_date,
        "available_slots": available_slots,
        "edit_booking": edit_booking_obj
    }

    return render(request,"userbookpg.html",context)

@login_required
def mybookings(request):

    now = timezone.localtime()

    active_bookings = Booking.objects.filter(
        customer=request.user,
        status__in=["pending", "accepted"]
    ).filter(
        booking_date__gte=now.date()
    ).order_by("-created_at")


    old_bookings = Booking.objects.filter(
        customer=request.user
    ).exclude(
        id__in=active_bookings.values_list("id", flat=True)
    ).order_by("-created_at")


    context = {
        "active_bookings": active_bookings,
        "old_bookings": old_bookings
    }

    return render(request, "mybookingspg.html", context)


@login_required
def delete_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )

    worker_email = booking.worker.email
    send_mail(
        subject="Booking Cancelled",
        message=f"""
                Hello {booking.worker.username},
                The following booking has been cancelled by customer:
                Date: {booking.booking_date}
                Time: {booking.booking_time}
                Slot is now available again. """,
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[worker_email],
        fail_silently=True
    )

    booking.delete()
    messages.success(request,"Booking cancelled successfully.")

    return redirect("mybookings")


@login_required
def useredit_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )
    return redirect(
        f"/userbooking/{booking.worker.id}/?date={booking.booking_date}&edit={booking.id}"
    )


@login_required
def userreject_booking(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        worker=request.user
    )
    booking.status = "rejected"
    booking.save()

    send_mail(
        subject="HirePro Booking Update",
        message=f"""
                Hello {booking.customer.username},
                Unfortunately your booking request was rejected by the worker.
                Worker: {booking.worker.username}
                Date: {booking.booking_date}
                Time: {booking.booking_time}
                Please try booking another available slot.
                Thank you for using HirePro.""",
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[booking.customer.email],
        fail_silently=True
    )

    messages.success(
        request,
        "Booking rejected."
    )

    return redirect("worker_bookings")



@login_required
def userdelete_booking(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )
    worker_email = booking.worker.email
    booking.delete()

    send_mail(
        subject="HirePro Booking Cancelled",
        message=f"""
                Hello,
                A customer has cancelled their booking.
                Customer: {request.user.username}
                Worker: {booking.worker.username}
                Slot is now available again.""",
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[worker_email],
        fail_silently=True
    )

    messages.success(
        request,
        "Booking deleted successfully."
    )

    return redirect("mybookings")

@login_required
def make_payments(request, booking_id=None):

    booking = None
    payment = None

    if booking_id:

        booking = get_object_or_404(
            Booking,
            id=booking_id,
            customer=request.user
        )

        try:
            payment = booking.payment
        except:
            payment = None

    transaction_history = Payments.objects.filter(
        booking__customer=request.user,
        payment_status="paid"
    ).order_by("-payment_date")

    if booking and payment and request.method == "POST":

        payment.payment_method = request.POST.get("payment_method")
        payment.transaction_id = str(uuid.uuid4())[:12]
        payment.payment_status = "paid"
        payment.payment_date = timezone.now()
        payment.save()

        messages.success(
            request,
            "Payment completed successfully!"
        )

        return redirect(
            "make_payments",
            booking_id=booking.id
        )
    
    context = {

        "booking": booking,
        "payment": payment,
        "transaction_history": transaction_history

    }
    return render(request,"userpaymentspg.html",context)


@login_required
def userreviews(request):

    today = now().date()

    # bookings eligible for completion confirmation
    confirmable_bookings = Booking.objects.filter(
        customer=request.user,
        booking_date__lt=today,
        status="accepted"
    ).select_related("worker")


    # completed bookings eligible for review
    completed_bookings = Booking.objects.filter(
        customer=request.user,
        status="completed"
    ).select_related("worker")


    # handle completion confirmation
    if request.method == "POST":

        booking_id = request.POST.get("booking_id")

        if booking_id:

            booking = Booking.objects.get(
                id=booking_id,
                customer=request.user
            )

            booking.status = "completed"
            booking.save()

            messages.success(
                request,
                "Work marked as completed. Please submit review."
            )


    # review history
    reviews = Review.objects.filter(
        customer=request.user
    ).select_related("worker").order_by("-created_at")


    # filters
    search_date = request.GET.get("date")
    search_skill = request.GET.get("skill")


    if search_date:

        reviews = reviews.filter(
            booking__booking_date=search_date
        )


    if search_skill:

        reviews = reviews.filter(
            booking__skill__icontains=search_skill
        )


    context = {

        "confirmable_bookings": confirmable_bookings,
        "completed_bookings": completed_bookings,
        "reviews": reviews

    }

    return render(
        request,
        "userreviewspg.html",
        context
    )

@login_required
def submit_review(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )
    # prevent duplicate reviews
    if Review.objects.filter(booking=booking).exists():
        messages.warning(
            request,
            "Review already submitted."
        )
        return redirect("userreviews")

    if request.method == "POST":
        rating = request.POST.get("rating")
        feedback = request.POST.get("feedback")
        Review.objects.create(
            booking=booking,
            worker=booking.worker,
            customer=request.user,
            rating=rating,
            feedback=feedback
        )
        messages.success(
            request,
            "Review submitted successfully."
        )
        return redirect("userreviews")
    
    return redirect("userreviews")


@login_required
def submit_review(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user,
        status="completed"
    )

    if hasattr(booking, "review"):
        messages.warning(
            request,
            "Review already submitted."
        )
        return redirect("customer_reviews")

    if request.method == "POST":
        rating = request.POST.get("rating")
        feedback = request.POST.get("feedback")

        review = Review.objects.create(
            booking=booking,
            customer=request.user,
            worker=booking.worker,
            rating=rating,
            feedback=feedback
        )

        send_mail(
            subject="New Customer Review Received",
            message=f"""
                    Hello {booking.worker.username},
                    You received a new review from {request.user.username}.
                    Rating: {rating}
                    Feedback:
                    {feedback}
                    Keep up the great work!
                    HirePro Team""",
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[booking.worker.email],
            fail_silently=True
        )

        messages.success(
            request,
            "Review submitted successfully!"
        )
        return redirect("userreviews")

@login_required
def edit_review(request, id):

    review = get_object_or_404(
        Review,
        id=id,
        customer=request.user
    )

    if request.method == "POST":
        review.rating = request.POST.get("rating")
        review.feedback = request.POST.get("feedback")
        review.save()

        messages.success(
            request,
            "Review updated successfully"
        )
    return redirect("userreviews")


@login_required
def delete_review(request, id):

    review = get_object_or_404(
        Review,
        id=id,
        customer=request.user
    )

    review.delete()
    messages.success(
        request,
        "Review deleted successfully"
    )

    return redirect("userreviews")