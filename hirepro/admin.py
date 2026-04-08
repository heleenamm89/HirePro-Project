from django.contrib import admin
from .models import *

# Register your models here.

admin.site.register(UserDetails)
admin.site.register(User)
admin.site.register(Skill)
admin.site.register(City)
admin.site.register(State)
admin.site.register(WorkerDetails)
