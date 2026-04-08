from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.contrib.auth.models import User
# Create your models here.

class User(AbstractUser):
    ROLE_CHOICES = [
        ('customer','Customer'),
        ('worker','Worker'),
        ('admin','Admin')
    ]
    role = models.CharField(max_length=20,choices=ROLE_CHOICES)

class State(models.Model):
    state = models.CharField(max_length=100)

    def __str__(self):
        return self.state


class City(models.Model):
    state = models.ForeignKey(State,on_delete=models.CASCADE)
    city = models.CharField(max_length=100)

    def __str__(self):
        return self.city

class UserDetails(models.Model):
    user = models.OneToOneField(User,on_delete=models.CASCADE)
    profile_pic = models.ImageField(upload_to='profiles/',blank=True)
    phone = models.IntegerField()   
    address = models.TextField()
    city = models.ForeignKey(City,on_delete=models.CASCADE)
    state = models.ForeignKey(State,on_delete=models.CASCADE)
    pincode = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

class Skill(models.Model):
    skill_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.skill_name

class WorkerDetails(models.Model):
    worker = models.OneToOneField(User,on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill,on_delete=models.CASCADE,null=True,blank=True)
    experience_years = models.IntegerField()
    about_worker = models.TextField(blank=True)
    id_proof = models.ImageField(upload_to='id_proofs/',blank=True)
    licence = models.FileField(upload_to='licence/',blank=True,null=True)
    verified = models.BooleanField(default=False) 

class WorkerCharges(models.Model):
    worker = models.ForeignKey(User,on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill,on_delete=models.CASCADE)
    per_hr_charge = models.DecimalField(max_digits=8,decimal_places=2)
    per_visit_charge = models.DecimalField(max_digits=8,decimal_places=2)

    
class WorkerAvailability(models.Model):
    worker = models.ForeignKey(User,on_delete=models.CASCADE)
    date = models.DateField(null=True)
    start_time = models.TimeField(null=True)
    end_time = models.TimeField(null=True)
    is_available = models.BooleanField(null=True,default=True)
    created_at = models.DateTimeField(null=True,auto_now_add=True)

    def __str__(self):
        return f"{self.worker} - {self.date} {self.start_time}-{self.end_time}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("pending","Pending"),
        ("accepted","Accepted"),
        ("rejected","Rejected"),
        ("cancelled","Cancelled"),
        ("completed","Completed"),
    ]


    customer = models.ForeignKey(User, related_name='customer', on_delete=models.CASCADE)
    worker = models.ForeignKey(User, related_name='worker', on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    booking_date = models.DateField(null=True)
    booking_time = models.TimeField(null=True)
    address = models.TextField(null=True)
    phone = models.CharField(null=True,max_length=15)
    suggestion = models.TextField(blank=True,null=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(null=True,auto_now_add=True)



class Schedule(models.Model):
    booking = models.OneToOneField(Booking,on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    service_status = models.CharField(max_length=50)

class Payments(models.Model):
    PAYMENT_STATUS = [
        ("not_required", "Not Required"),
        ("pending", "Pending"),
        ("paid", "Paid"),
    ]
    booking = models.OneToOneField(Booking,on_delete=models.CASCADE,related_name="payment")
    amount = models.DecimalField(max_digits=10,decimal_places=2)
    tax = models.DecimalField(max_digits=10,decimal_places=2,default=0)
    total_amount = models.DecimalField(max_digits=10,decimal_places=2,default=0)
    payment_method = models.CharField( max_length=50,blank=True,null=True)
    payment_status = models.CharField(max_length=20,choices=PAYMENT_STATUS,default="not_required")
    transaction_id = models.CharField(max_length=100,blank=True,null=True)
    payment_date = models.DateTimeField(blank=True,null=True)


class WorkerRating(models.Model):
    worker = models.OneToOneField(User,on_delete=models.CASCADE)
    average_rating = models.FloatField(default=0)
    total_reviews = models.IntegerField(default=0)


class Review(models.Model):
    booking = models.OneToOneField(Booking,on_delete=models.CASCADE,related_name="review")
    customer = models.ForeignKey(User,on_delete=models.CASCADE)
    worker = models.ForeignKey(User,related_name='worker_reviews',on_delete=models.CASCADE)
    rating = models.IntegerField()
    feedback = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.customer.username} → {self.worker.username}"

class Enquiry(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('replied', 'Replied'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    subject = models.CharField(max_length=255)
    message = models.TextField()
    admin_reply = models.TextField(blank=True,null=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    replied_at = models.DateTimeField(null=True,blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.subject}"




