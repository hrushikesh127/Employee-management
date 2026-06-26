from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('viewemp/', views.viewemp, name='viewemp'),
    path('addemp/', views.addemp, name='addemp'),
    path('removeemp/', views.removeemp, name='removeemp'),
    path('delete/<int:sid>/', views.deletemp, name='deletemp'),
    path('update/', views.updateemp, name='update'),
    path('gotoupdate/<int:sid>/', views.gotoupdate, name='gotoupdate'),
    path('update_record/<int:sid>/', views.update_record, name='update_record'),
    path('gotosignup/', views.gotosignup, name='gotosignup'),
    path('gotologin/', views.gotologin, name='gotologin'),
    path('signup/', views.handlesignup, name='signup'),
    path('login/', views.handlelogin, name='login'),
    path('logout/', views.handlelogout, name='logout'),
    path('gotoemail/<int:sid>/', views.gotoemail, name='gotoemail'),
    path('sendemail/', views.handlesend, name='handlesend'),
    path('dashboard/', views.emp_dashboard, name='emp_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('assign-task/', views.assign_task, name='assign_task'),
    path('update-status/<int:task_id>/', views.update_task_status, name='update_task_status'),
    path('delete-task/<int:task_id>/', views.delete_task, name='delete_task'),
    path('mark-read/<int:notification_id>/', views.mark_notification_as_read, name='mark_notification_as_read'),
    path('report-issue/', views.report_issue, name='report_issue'),
]
