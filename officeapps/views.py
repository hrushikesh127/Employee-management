from django.shortcuts import render, HttpResponse, redirect
from .models import employee, company, Profile, Task, Notification
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q, Count
from django.contrib import messages
from django.utils import timezone

# Create your views here.

def index(request):
    if not request.user.is_authenticated:
        return redirect('gotologin')
    
    if hasattr(request.user, 'profile') and request.user.profile.role == 'Employee':
        return redirect('emp_dashboard')
        
    return redirect('admin_dashboard')

def viewemp(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    sort_by = request.GET.get('sort', 'id')
    order = 'asc'
    
    if sort_by.endswith('_desc'):
        sort_by = sort_by[:-5]
        order = 'desc'
    
    field_map = {
        'name': 'firstname',
        'salary': 'salary',
        'id': 'id'
    }
    
    db_field = field_map.get(sort_by, 'id')
    if order == 'desc':
        db_field = '-' + db_field
        
    query = request.GET.get('query')
    if query:
        emp = employee.objects.filter(user__profile__role='Employee').filter(
            Q(firstname__icontains=query) | 
            Q(lastname__icontains=query) | 
            Q(dept__icontains=query) | 
            Q(role__icontains=query)
        ).prefetch_related('user__tasks').order_by(db_field)
    else:
        emp = employee.objects.filter(user__profile__role='Employee').prefetch_related('user__tasks').order_by(db_field)
        
    return render(request, 'viewemp.html', {'emp': emp})

def admin_dashboard(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    emp = employee.objects.filter(user__profile__role='Employee').prefetch_related('user__tasks')
    
    # Performance Data for Graph
    perf_data = emp.annotate(
        total=Count('user__tasks'),
        completed=Count('user__tasks', filter=Q(user__tasks__status='Completed'))
    ).order_by('firstname')
    
    chart_data = {
        'names': [f"{e.firstname} {e.lastname}" for e in perf_data],
        'total': [e.total for e in perf_data],
        'completed': [e.completed for e in perf_data]
    }
    
    # Summary Statistics
    emp_count = emp.count()
    all_tasks = Task.objects.all()
    total_tasks = all_tasks.count()
    completed_tasks = all_tasks.filter(status='Completed').count()
    
    stats = {
        'total_employees': emp_count,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'completion_rate': int((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0)
    }
    
    return render(request, 'admin_dashboard.html', {
        'chart_data': chart_data,
        'stats': stats
    })
def report_issue(request):
    if not request.user.is_authenticated:
        return redirect('gotologin')
        
    if request.method == "POST":
        subject = request.POST.get('subject')
        description = request.POST.get('description')
        
        if not subject or not description:
            messages.error(request, "Subject and Description are required.")
            return redirect('emp_dashboard')
            
        # Notify Admins
        admins = User.objects.filter(profile__role='Admin')
        for admin in admins:
            Notification.objects.create(
                user=admin,
                sender=request.user,
                message=f"ISSUE REPORT: {subject} (reported by {request.user.username})"
            )
            
        messages.success(request, "Your issue has been reported to the administration.")
        return redirect('emp_dashboard')
        
    return redirect('emp_dashboard')

def addemp(request):
    if request.method == "POST":
        fn = request.POST.get('firstname')
        ln = request.POST.get('lastname')
        sal = request.POST.get('salary')
        dep = request.POST.get('dept')
        rol = request.POST.get('role')
        age = request.POST.get('age')
        email = request.POST.get('email')
        image = request.FILES.get('profile_photo')
        
        emp = employee.objects.create(
            firstname=fn, lastname=ln, salary=sal, 
            dept=dep, role=rol, age=age, email=email,
            user=request.user, image=image
        )
        messages.success(request, f"Employee {fn} {ln} has been added successfuly!")
        return redirect('viewemp')
    
    return render(request, 'index.html')

def removeemp(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    query = request.GET.get('query')
    if query:
        emp = employee.objects.filter(user__profile__role='Employee').filter(
            Q(firstname__icontains=query) | 
            Q(lastname__icontains=query)
        )
    else:
        emp = employee.objects.filter(user__profile__role='Employee')
    return render(request, 'removeemp.html', {'emp': emp})

def deletemp(request, sid):
    emp = employee.objects.get(id=sid)
    name = f"{emp.firstname} {emp.lastname}"
    emp.delete()
    messages.success(request, f"Employee {name} has been removed from the registry.")
    return redirect('removeemp')

def updateemp(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    query = request.GET.get('query')
    if query:
        emp = employee.objects.filter(user__profile__role='Employee').filter(
            Q(firstname__icontains=query) | 
            Q(lastname__icontains=query)
        )
    else:
        emp = employee.objects.filter(user__profile__role='Employee')
    return render(request, 'filteremp.html', {'emp': emp})

def gotoupdate(request, sid):
    emp = employee.objects.get(id=sid)
    return render(request, 'update.html', {'emps': emp})

def update_record(request, sid):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    if request.method == "POST":
        emp = employee.objects.get(id=sid)
        emp.firstname = request.POST.get('first_name')
        emp.lastname = request.POST.get('last_name')
        emp.email = request.POST.get('email')
        emp.age = request.POST.get('age')
        emp.salary = request.POST.get('salary')
        emp.dept = request.POST.get('dept')
        emp.role = request.POST.get('role')
        
        if request.FILES.get('image'):
            emp.image = request.FILES.get('image')
            
        emp.save()
        messages.success(request, f"Employee {emp.firstname}'s details have been updated.")
        return redirect('viewemp')
        
    return redirect('viewemp')

def handlesignup(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('pass')
        role = request.POST.get('role')
        
        if role != 'Employee':
            messages.error(request, "Only Employee registration is allowed here.")
            return redirect('gotosignup')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, "This email is already registered.")
            return redirect('gotosignup')
            
        try:
            myuser = User.objects.create_user(username, username, password)
            myuser.save()
            
            profile = Profile.objects.create(user=myuser, role=role)
            
            fn = request.POST.get('firstname')
            ln = request.POST.get('lastname')
            ph = request.POST.get('phone')
            addr = request.POST.get('address')
            dep = request.POST.get('dept')
            pos = request.POST.get('position')
            jd = request.POST.get('joining_date')
            comp = request.POST.get('emp_company')
            img = request.FILES.get('profile_photo')
            
            profile.phone = ph
            profile.address = addr
            profile.save()
            
            employee.objects.create(
                firstname=fn, lastname=ln, email=username,
                phone=ph, address=addr, dept=dep, role=pos,
                joining_date=jd, image=img, user=myuser
            )

            login(request, myuser)
            messages.success(request, f"Welcome to Office Ops! You are registered as {role}.")
            return redirect('index')
            
        except Exception as e:
            messages.error(request, f"Registration failed: {str(e)}")
            return redirect('gotosignup')
            
    return redirect('gotosignup')

def gotosignup(request):
    return render(request, 'signup.html')

def gotologin(request):
    return render(request, 'login.html')

def handlelogin(request):
    if request.method == "POST":
        name = request.POST.get('username')
        passs = request.POST.get('password')
        role = request.POST.get('role')
        
        if role == 'Admin':
            if name == 'hrushi07' and passs == '123456':
                user = User.objects.filter(username=name).first()
                if not user:
                    # User might not exist yet, let's create it
                    user = User.objects.create_user(name, 'admin@example.com', passs)
                    user.save()
                    Profile.objects.create(user=user, role='Admin')
                    company.objects.create(user=user, company_name="Adminstrative Company")
                else:
                    # User exists, optionally reset their password to the default if it doesn't match
                    if not user.check_password(passs):
                        user.set_password(passs)
                        user.save()
                    
                    # Ensure the profile exists, as a pre-existing superuser might lack one
                    if not hasattr(user, 'profile'):
                        Profile.objects.create(user=user, role='Admin')
                
                user = authenticate(username=name, password=passs)
                if user is not None:
                    login(request, user)
                    messages.success(request, f"Welcome back, Admin!")
                    return redirect('index')
                    
            messages.error(request, "Invalid Admin credentials.")
            return redirect('gotologin')
            
        else: # Employee
            user = authenticate(username=name, password=passs)
            
            if user is not None:
                if not hasattr(user, 'profile') or user.profile.role != 'Employee':
                    messages.error(request, "Invalid login for Employee role.")
                    return redirect('gotologin')
                    
                login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect('emp_dashboard')
            else:
                messages.error(request, "Invalid credentials.")
                return redirect('gotologin')
            
    return redirect('gotologin')

def handlelogout(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "Logged out successfully.")
        return redirect('index')
    return redirect('index')

def emp_dashboard(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Employee':
        return redirect('index')
    
    emp_record = employee.objects.filter(user=request.user).first()
    tasks = Task.objects.filter(assigned_to=request.user).order_by('deadline')
    
    # Calculate Summary
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='Completed').count()
    pending_tasks = total_tasks - completed_tasks
    
    context = {
        'emp': emp_record,
        'tasks': tasks,
        'summary': {
            'total': total_tasks,
            'completed': completed_tasks,
            'pending': pending_tasks,
            'completion_rate': int((completed_tasks / total_tasks * 100) if total_tasks > 0 else 0)
        }
    }
    return render(request, 'emp_dashboard.html', context)

def assign_task(request):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        return redirect('index')
        
    if request.method == "POST":
        title = request.POST.get('title')
        desc = request.POST.get('description')
        deadline = request.POST.get('deadline')
        emp_id = request.POST.get('emp_id') # This is the User ID
        
        if not title or not desc or not deadline:
            messages.error(request, "All fields (Title, Description, Deadline) are required to assign a task.")
            return redirect('viewemp')
            
        try:
            assigned_user = User.objects.get(id=emp_id)
            if not hasattr(assigned_user, 'profile') or assigned_user.profile.role != 'Employee':
                messages.error(request, "Task cannot be assigned to an admin or invalid user.")
                return redirect('viewemp')
                
            Task.objects.create(
                title=title,
                description=desc,
                deadline=deadline,
                assigned_to=assigned_user
            )
            messages.success(request, f"Task '{title}' has been assigned to {assigned_user.username}.")
        except User.DoesNotExist:
            messages.error(request, "Selected employee does not exist.")
            
        return redirect('viewemp')
    return redirect('viewemp')

def update_task_status(request, task_id):
    if not request.user.is_authenticated:
        return redirect('gotologin')
        
    task = Task.objects.get(id=task_id)
    if task.assigned_to != request.user:
        messages.error(request, "Unauthorized action.")
        return redirect('emp_dashboard')
        
    if request.method == "POST":
        new_status = request.POST.get('status')
        old_status = task.status
        task.status = new_status
        task.save()
        
        if new_status == 'Completed' and old_status != 'Completed':
            # Notify Admins
            admin_users = User.objects.filter(profile__role='Admin')
            for admin in admin_users:
                Notification.objects.create(
                    user=admin,
                    sender=request.user,
                    message=f"Employee {request.user.username} has completed the task: '{task.title}'"
                )
        
        messages.success(request, f"Task '{task.title}' status updated to {new_status}.")
        
    return redirect('emp_dashboard')

def mark_notification_as_read(request, notification_id):
    if not request.user.is_authenticated:
        return redirect('gotologin')
        
    try:
        notification = Notification.objects.get(id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        return redirect(request.META.get('HTTP_REFERER', 'index'))
    except Notification.DoesNotExist:
        return redirect('index')

def gotoemail(request, sid):
    emp = employee.objects.get(id=sid)
    return render(request, 'email.html', {'data': emp})

def handlesend(request):
    if request.method == "POST":
        return render(request, 'succes_email.html')
    return redirect('index')

def delete_task(request, task_id):
    if not request.user.is_authenticated or request.user.profile.role != 'Admin':
        messages.error(request, "Only administrators can remove tasks.")
        return redirect('index')
        
    try:
        task = Task.objects.get(id=task_id)
        title = task.title
        task.delete()
        messages.success(request, f"Task '{title}' has been successfully removed.")
    except Task.DoesNotExist:
        messages.error(request, "The task you're trying to delete does not exist.")
        
    return redirect('viewemp')
