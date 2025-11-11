from flask import Blueprint, render_template, request, flash, jsonify, redirect, url_for
from flask_login import login_required, current_user
from .models import Note, User, RequestType, Request
from . import db
import json
from .forms import *
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
import string
from .email_utils import send_new_user_email
import os
from werkzeug.utils import secure_filename
from website.models import Request
from website import db
from sqlalchemy.orm import joinedload
from datetime import datetime
from flask import session




views = Blueprint('views', __name__)

@views.route('/', methods=['GET', 'POST'])
@login_required
def home():
    form = NoteForm()
    if form.validate_on_submit():
        note = form.note.data
        
        new_note = Note(data=note, user_id=current_user.id)
        db.session.add(new_note)
        db.session.commit()
        flash('Note added!', category='success')
        return redirect(url_for('views.home'))
    
    # Check if this is the user's first login
    if current_user.first_login:
        return redirect(url_for('views.change_password'))
    
    
    # Route to different home pages based on user role
    if current_user.role == 'admin':
            total_users = User.query.count()
            pending_requests = Request.query.filter_by(status='Pending').count()
            approved_requests = Request.query.filter_by(status='Approved').count()
            rejected_requests = Request.query.filter_by(status='Rejected').count()
    
            return render_template(
                "admin_home.html",
                user=current_user,
                form=form,
                total_users=total_users,
                pending_requests=pending_requests,
                approved_requests=approved_requests,
                rejected_requests=rejected_requests
            )
    elif current_user.role == 'manager':
        # Show only requests where the current user is the assigned approver
        requests = Request.query \
            .filter_by(status='Pending', current_approver_id=current_user.id) \
            .order_by(Request.created_at.desc()) \
            .all()
        
        # Get counts for approved and rejected requests
        approved_count = Request.query.filter_by(manager_id=current_user.id, status='Approved').count()
        rejected_count = Request.query.filter_by(manager_id=current_user.id, status='Rejected').count()
        
        # Get recently handled requests
        recent_handled = Request.query \
            .filter(Request.manager_id == current_user.id, 
                   Request.status.in_(['Approved', 'Rejected'])) \
            .order_by(Request.created_at.desc()) \
            .limit(3) \
            .all()
    
        return render_template(
            "manager_home.html",
            user=current_user,
            form=form,
            submitted_requests=requests,
            approved_count=approved_count,
            rejected_count=rejected_count,
            recent_handled=recent_handled
        )
    
    else:  # Default to employee view
        # Get recent requests for this employee
        recent_requests = Request.query \
            .filter_by(user_id=current_user.id) \
            .order_by(Request.created_at.desc()) \
            .limit(5) \
            .all()
        
        # Get counts for request statuses
        pending_count = Request.query.filter_by(user_id=current_user.id, status='Pending').count()
        approved_count = Request.query.filter_by(user_id=current_user.id, status='Approved').count()
        rejected_count = Request.query.filter_by(user_id=current_user.id, status='Rejected').count()
        
        return render_template(
            "employee_home.html", 
            user=current_user, 
            form=form,
            recent_requests=recent_requests,
            pending_count=pending_count,
            approved_count=approved_count,
            rejected_count=rejected_count
        )

@views.route('/delete-note', methods=['POST'])
def delete_note():  
    note = json.loads(request.data)
    noteId = note['noteId']
    note = Note.query.get(noteId)
    if note:
        if note.user_id == current_user.id:
            db.session.delete(note)
            db.session.commit()
    
    return jsonify({})

@views.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()

    # Add this block to calculate request stats
    pending_count = approved_count = rejected_count = 0
    if current_user.role == 'manager':
        pending_count = Request.query.filter_by(manager_id=current_user.id, status='Pending').count()
        approved_count = Request.query.filter_by(manager_id=current_user.id, status='Approved').count()
        rejected_count = Request.query.filter_by(manager_id=current_user.id, status='Rejected').count()
    elif current_user.role == 'employee':
        pending_count = Request.query.filter_by(user_id=current_user.id, status='Pending').count()
        approved_count = Request.query.filter_by(user_id=current_user.id, status='Approved').count()
        rejected_count = Request.query.filter_by(user_id=current_user.id, status='Rejected').count()

    if request.method == 'GET':
        form.first_name.data = current_user.first_name
        form.email.data = current_user.email

    if form.validate_on_submit():
        # Check for duplicate email
        if current_user.email != form.email.data:
            existing_user = User.query.filter_by(email=form.email.data).first()
            if existing_user:
                flash('Email already exists.', category='error')
                return render_template("profile.html", user=current_user, form=form,
                                       pending_count=pending_count,
                                       approved_count=approved_count,
                                       rejected_count=rejected_count)

        # Password update flow
        if form.new_password.data:
            if not form.current_password.data:
                flash('Current password is required to set a new password.', category='error')
                return render_template("profile.html", user=current_user, form=form,
                                       pending_count=pending_count,
                                       approved_count=approved_count,
                                       rejected_count=rejected_count)
            if not check_password_hash(current_user.password, form.current_password.data):
                flash('Current password is incorrect.', category='error')
                return render_template("profile.html", user=current_user, form=form,
                                       pending_count=pending_count,
                                       approved_count=approved_count,
                                       rejected_count=rejected_count)

            current_user.password = generate_password_hash(form.new_password.data, method='pbkdf2:sha256')

        if current_user.first_login:
            current_user.first_login = False
            flash('Password successfully changed!', category='success')

        current_user.first_name = form.first_name.data
        current_user.email = form.email.data

        db.session.commit()
        flash('Profile updated successfully!', category='success')
        return redirect(url_for('views.profile'))

    return render_template("profile.html", user=current_user, form=form,
                           pending_count=pending_count,
                           approved_count=approved_count,
                           rejected_count=rejected_count)


@views.route('/team')
@login_required
def team():
    if current_user.role not in ['manager', 'admin']:
        flash('Access denied.', category='error')
        return redirect(url_for('views.home'))
    
    # Query all users who have the current user as their manager
    team_members = User.query.filter_by(manager_id=current_user.id).all()
    
    return render_template("team.html", user=current_user, team_members=team_members)

def generate_random_password(length=10):
    """Generate a random password"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for i in range(length))


@views.route('/users', methods=['GET', 'POST'])
@login_required
def users():
    if current_user.role != 'admin':
        flash('Access denied.', category='error')
        return redirect(url_for('views.home'))
    
    search_form = UserSearchForm()
    create_form = UserForm()
    edit_form = UserForm()
    
    # Populate manager choices for the forms
    managers = User.query.filter(User.role.in_(['manager', 'admin'])).all()
    manager_choices = [(0, '-- No Manager --')] + [(m.id, f"{m.first_name} ({m.email})") for m in managers]
    
    create_form.manager_id.choices = manager_choices
    edit_form.manager_id.choices = manager_choices
    
    # Handle search and filtering
    search_query = request.args.get('search', '')
    role_filter = request.args.get('role_filter', 'all')
    
    # Query users based on search and filter
    query = User.query
    
    if search_query:
        query = query.filter(
            (User.email.like(f'%{search_query}%')) | 
            (User.first_name.like(f'%{search_query}%'))
        )
    
    if role_filter != 'all':
        query = query.filter(User.role == role_filter)
    
    all_users = query.all()
    
    return render_template(
        "users.html", 
        user=current_user, 
        users=all_users, 
        search_form=search_form,
        create_form=create_form,
        edit_form=edit_form,
        search_query=search_query,
        role_filter=role_filter
    )

@views.route('/create-user', methods=['POST'])
@login_required
def create_user():
    if current_user.role != 'admin':
        flash('Access denied.', category='error')
        return redirect(url_for('views.home'))
    
    # Repopulate choices for validation
    managers = User.query.filter(User.role.in_(['manager', 'admin'])).all()
    manager_choices = [(0, '-- No Manager --')] + [(m.id, f"{m.first_name} ({m.email})") for m in managers]
    
    form = UserForm()
    form.manager_id.choices = manager_choices
    
    if form.validate_on_submit():
        email = form.email.data
        first_name = form.first_name.data
        role = form.role.data
        manager_id = form.manager_id.data if form.manager_id.data > 0 else None
        
        # Check if user with this email already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already exists.', category='error')
            return redirect(url_for('views.users'))
        
        # Generate a random password if none provided
        if not form.password.data:
            password = generate_random_password()
        else:
            password = form.password.data
        
        # Create new user
        new_user = User(
            email=email,
            first_name=first_name,
            role=role,
            manager_id=manager_id,
            password=generate_password_hash(password, method='pbkdf2:sha256'),
            first_login=True  # Set first login flag
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        # Send email with login credentials if requested
        if form.send_email.data:
            try:
                email_sent = send_new_user_email(new_user, password)
                if email_sent:
                    flash(f'User created and email sent to {email}!', category='success')
                else:
                    flash(f'User created but email could not be sent. Flask-Mail not installed.', category='warning')
            except Exception as e:
                flash(f'User created but email could not be sent: {str(e)}', category='warning')
        else:
            flash('User created successfully!', category='success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{field}: {error}', category='error')
    
    return redirect(url_for('views.users'))

@views.route('/update-user/<int:user_id>', methods=['POST'])
@login_required
def update_user(user_id):
    if current_user.role != 'admin':
        flash('Access denied.', category='error')
        return redirect(url_for('views.home'))
    
    # Repopulate choices for validation
    managers = User.query.filter(User.role.in_(['manager', 'admin'])).all()
    manager_choices = [(0, '-- No Manager --')] + [(m.id, f"{m.first_name} ({m.email})") for m in managers]
    
    form = UserForm()
    form.manager_id.choices = manager_choices
    
    if form.validate_on_submit():
        user = User.query.get(user_id)
        
        if not user:
            flash('User not found.', category='error')
            return redirect(url_for('views.users'))
        
        # Check if email is being changed and if it already exists
        if user.email != form.email.data:
            existing_user = User.query.filter_by(email=form.email.data).first()
            if existing_user:
                flash('Email already exists.', category='error')
                return redirect(url_for('views.users'))
        
        # Update user details
        user.email = form.email.data
        user.first_name = form.first_name.data
        user.role = form.role.data
        user.manager_id = form.manager_id.data if form.manager_id.data > 0 else None
        
        # Update password if provided
        password_changed = False
        if form.password.data:
            user.password = generate_password_hash(form.password.data, method='pbkdf2:sha256')
            user.first_login = True  # Reset first login flag
            password_changed = True
        
        db.session.commit()
        
        # Send email with new credentials if requested
        if form.send_email.data and password_changed:
            try:
                send_new_user_email(user, form.password.data)
                flash(f'User updated and email sent to {user.email}!', category='success')
            except Exception as e:
                flash(f'User updated but email could not be sent: {str(e)}', category='warning')
        else:
            flash('User updated successfully!', category='success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{field}: {error}', category='error')
    
    return redirect(url_for('views.users'))

@views.route('/delete-user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        flash('Access denied.', category='error')
        return redirect(url_for('views.home'))
    
    user = User.query.get(user_id)
    
    if not user:
        flash('User not found.', category='error')
        return redirect(url_for('views.users'))
    
    # Prevent deleting yourself
    if user.id == current_user.id:
        flash('You cannot delete your own account.', category='error')
        return redirect(url_for('views.users'))
    
    db.session.delete(user)
    db.session.commit()
    
    flash('User deleted successfully!', category='success')
    return redirect(url_for('views.users'))



@views.route('/request-types', methods=['GET', 'POST'])
@login_required
def request_types():
    if not current_user.is_admin:
        flash("You do not have permission to view this page.", category="error")
        return redirect(url_for('views.home'))

    # Handle POST request to add a new request type
    if request.method == 'POST':
        request_name = request.form.get('request_name')
        request_details = request.form.get('request_details')
        
        if not request_name:
            flash("Request Type name cannot be empty.", category="warning")
        elif RequestType.query.filter_by(name=request_name).first():
            flash("Request Type already exists.", category="warning")
        else:
            new_request = RequestType(name=request_name, details=request_details)
            try:
                db.session.add(new_request)
                db.session.commit()
                flash("Request Type added successfully!", category="success")
            except Exception as e:
                db.session.rollback()
                flash(f"Error adding request type: {str(e)}", category="danger")

    # Fetch all request types to display in the table
    requests = RequestType.query.all()
    return render_template('request-types.html', requests=requests, user=current_user)


@views.route('/delete-request-type/<int:request_id>', methods=['POST'])
@login_required
def delete_request_type(request_id):
    if not current_user.is_admin:
        flash("You do not have permission to perform this action.", category="error")
        return redirect(url_for('views.home'))

    request_type = RequestType.query.get(request_id)
    if request_type:
        db.session.delete(request_type)
        db.session.commit()
        flash("Request Type deleted successfully!", category="success")
    else:
        flash("Request Type not found.", category="warning")

    return redirect(url_for('views.request_types'))

@views.route('/edit-request-type/<int:request_id>', methods=['GET', 'POST'])
@login_required
def edit_request_type(request_id):
    request_type = RequestType.query.get_or_404(request_id)

    if request.method == 'POST':
        request_type.name = request.form['request_name']
        request_type.details = request.form['request_details']
        request_type.approval_levels = request.form['approval_levels']
        db.session.commit()
        flash('Request type updated!', 'success')
        return redirect(url_for('views.request_types'))

    return render_template('edit-request-type.html', request=request_type, user=current_user)
# Profile Picture Upload
@views.route('/upload-profile-picture', methods=['GET', 'POST'])
@login_required
def upload_profile_picture():
    if request.method == 'POST':
        file = request.files['profile_pic']
        if file:
            filename = secure_filename(file.filename)
            path = os.path.join('website/static/img', filename)
            file.save(path)
            # Optional: You can update current_user.profile_picture = filename and commit to DB
            flash('Profile picture uploaded successfully!', 'success')
            return redirect(url_for('views.upload_profile_picture'))

    return render_template('upload_picture.html', user=current_user)



@views.route('/request', methods=['GET'])
def request_landing():
    return render_template('request_landing.html', user=current_user)

@views.route('/request/vacation', methods=['GET', 'POST'])
def vacation_request():
    form = VacationForm()
    if form.validate_on_submit():
        # Store form data in a structured JSON format
        request_data = {
            'start_date': form.start_date.data.strftime('%Y-%m-%d'),
            'end_date': form.end_date.data.strftime('%Y-%m-%d'),
            'description': form.description.data
        }
        
        new_request = Request(
            title="Vacation Request",
            description=json.dumps(request_data),  # Store as JSON
            user_id=current_user.id,
            status='Pending',
            request_type='Vacation'
        )

        if current_user.manager:
            new_request.current_approver_id = current_user.manager.id

            # Send email notification to manager
            manager_email = current_user.manager.email
            email_subject = f"New Vacation Request from {current_user.first_name}"
            email_body = f"""
            <h2>New Vacation Request Requires Your Approval</h2>
            <p><strong>Employee:</strong> {current_user.first_name} ({current_user.email})</p>
            <p><strong>Request Type:</strong> Vacation</p>
            <p><strong>Date Range:</strong> {request_data['start_date']} to {request_data['end_date']}</p>
            <p><strong>Description:</strong> {request_data['description']}</p>
            <p>Please log in to the system to approve or reject this request.</p>
            """
            send_email(manager_email, email_subject, email_body)
        
        db.session.add(new_request)
        db.session.commit()
    
        flash('Vacation request submitted successfully!', category='success')
        return redirect(url_for('views.vacation_request'))
    
    return render_template('vacation_request.html', form=form, user=current_user)

@views.route('/request/pto', methods=['GET', 'POST'])
@login_required
def pto_request():
    form = PTOForm()
    if form.validate_on_submit():
        # Store form data in a structured JSON format
        request_data = {
            'start_date': form.start_date.data.strftime('%Y-%m-%d'),
            'end_date': form.end_date.data.strftime('%Y-%m-%d'),
            'reason': form.reason.data
        }
        
        new_request = Request(
            title="PTO Request",
            description=json.dumps(request_data),  # Store as JSON
            user_id=current_user.id,
            status='Pending',
            request_type='PTO'
        )

        if current_user.manager:
            new_request.current_approver_id = current_user.manager.id
        
        db.session.add(new_request)
        db.session.commit()
        flash('PTO request submitted successfully!', category='success')
        return redirect(url_for('views.pto_request'))
    return render_template('pto_request.html', form=form, user=current_user)


@views.route('/request/sick', methods=['GET', 'POST'])
@login_required
def sick_request():
    form = SickLeaveForm()
    if form.validate_on_submit():
        # Store form data in a structured JSON format
        request_data = {
            'start_date': form.start_date.data.strftime('%Y-%m-%d'),
            'end_date': form.end_date.data.strftime('%Y-%m-%d'),
            'reason': form.reason.data
        }
        
        new_request = Request(
            title="Sick Leave Request",
            description=json.dumps(request_data),  # Store as JSON
            user_id=current_user.id,
            status='Pending',
            request_type='Sick Leave'
        )

        if current_user.manager:
            new_request.current_approver_id = current_user.manager.id
        
        db.session.add(new_request)
        db.session.commit()
        flash('Sick leave request submitted successfully!', category='success')
        return redirect(url_for('views.sick_request'))
    return render_template('sick_request.html', form=form, user=current_user)

@views.route('/request/supplies', methods=['GET', 'POST'])
@login_required
def supplies_request():
    form = SuppliesForm()
    if form.validate_on_submit():
        # Store form data in a structured JSON format
        request_data = {
            'item': form.item.data,
            'quantity': form.quantity.data,
            'description': form.description.data
        }
        
        new_request = Request(
            title="Supplies Request",
            description=json.dumps(request_data),  # Store as JSON
            user_id=current_user.id,
            status='Pending',
            request_type='Supplies'
        )

        if current_user.manager:
            new_request.current_approver_id = current_user.manager.id
        
        db.session.add(new_request)
        db.session.commit()
        flash('Supplies request submitted successfully!', category='success')
        return redirect(url_for('views.supplies_request'))
    return render_template('supplies_request.html', form=form, user=current_user)

@views.route('/request/<int:request_id>', methods=['GET', 'POST'])
@login_required
def view_request(request_id):
    req = Request.query.options(joinedload(Request.user)).get_or_404(request_id)

    # Authorization check
    if req.current_approver_id != current_user.id and not current_user.is_admin:
        flash("Unauthorized access", "danger")
        return redirect(url_for('views.home'))
    

    #  Handle Approve/Reject form actions
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'approve':
            req.status = 'Approved'
            flash("Request approved ✅", category="success")
        elif action == 'reject':
            req.status = 'Rejected'
            flash("Request rejected ❌", category="danger")
        else:
            flash("Invalid action ❗", category="warning")

        db.session.commit()
        return redirect(url_for('views.view_request', request_id=req.id))

    return render_template('request_detail.html', request=req)

@views.route('/manager/history')
@login_required
def manager_history():
    if current_user.role != 'manager':
        return redirect(url_for('home'))

    history = Request.query \
        .filter(
            Request.approval_history.contains(f'"approver": "{current_user.first_name}"')
        ) \
        .order_by(Request.created_at.desc()) \
        .all()

    return render_template('manager_history.html', requests=history)




@views.route('/my_requests')
@login_required
def my_requests():


    pending = Request.query.filter_by(user_id=current_user.id, status='Pending').all()
    approved = Request.query.filter_by(user_id=current_user.id, status='Approved').all()
    denied = Request.query.filter_by(user_id=current_user.id, status='Rejected').all()
    

    return render_template('employee_requests.html', pending=pending, approved=approved, denied=denied)

@views.route('/approve_request/<int:request_id>', methods=['POST'])
@login_required
def approve_request(request_id):
    req = Request.query.get_or_404(request_id)

    # Authorization check
    is_current_approver = req.current_approver_id == current_user.id
    was_previous_approver = (
        req.approval_history and
        current_user.first_name in req.approval_history and
        current_user.role == 'manager'
    )
    
    if not (is_current_approver or was_previous_approver or current_user.is_admin):
        flash("Unauthorized access", "danger")
        return redirect(url_for('views.home'))
    

    # Log approval history
    history = json.loads(req.approval_history or "[]")
    history.append({
        "approver": current_user.first_name,
        "action": "Approved",
        "timestamp": datetime.utcnow().isoformat()
    })
    req.approval_history = json.dumps(history)

    # Record the approver
    employee = User.query.get(req.user_id)
    req.manager_id = current_user.id

    if req.approval_stage == 1 and req.request_type in ['Vacation', 'PTO']:
        # Determine second-level manager if applicable
        current_manager = User.query.get(current_user.id)
        next_manager = current_manager.manager
        

        if next_manager:
            req.approval_stage = 2
            req.current_approver_id = next_manager.id

            # Notify second-level manager
            email_subject = f"Request Escalated: {req.request_type} from {employee.first_name}"
            email_body = (
                f"<h2>A Request Has Been Escalated to You</h2>"
                f"<p><strong>Employee:</strong> {employee.first_name} ({employee.email})</p>"
                f"<p><strong>Request Type:</strong> {req.request_type}</p>"
                f"<p><strong>First Approval By:</strong> {current_user.first_name}</p>"
                f"<p><strong>Status:</strong> Awaiting your approval</p>"
                f"<p>Please log in to the system to review this request.</p>"
            )
            send_email(next_manager.email, email_subject, email_body)
        else:
            # No 2nd-level manager, approve directly
            req.status = "Approved"
            req.current_approver_id = None

            email_subject = f"Your {req.request_type} Request Has Been Approved"
            email_body = (
                f"<h2>Request Approved</h2>"
                f"<p>Your {req.request_type} request has been approved.</p>"
            )
            send_email(employee.email, email_subject, email_body)
    else:
        # Final approval (stage 2 or any other type)
        req.status = "Approved"
        req.current_approver_id = None

        email_subject = f"Your {req.request_type} Request Has Been Approved"
        email_body = (
            f"<h2>Request Approved</h2>"
            f"<p>Your {req.request_type} request has been approved.</p>"
        )
        send_email(employee.email, email_subject, email_body)

    db.session.commit()
    flash("Request approved successfully.", "success")
    return redirect(url_for('views.home', request_id=request_id))



@views.route('/deny_request/<int:request_id>', methods=['POST'])
@login_required
def deny_request(request_id):
    req = Request.query.get_or_404(request_id)

    if req.current_approver_id != current_user.id and not current_user.is_admin:
        flash("Unauthorized access", "danger")
        return redirect(url_for('views.home'))
    
    # Get the employee who submitted the request
    employee = User.query.get(req.user_id)
    req.manager_id = current_user.id  # Record who denied the request
    

    # Log the denial action
    history = json.loads(req.approval_history or "[]")
    history.append({
        "approver": current_user.first_name,
        "action": "Denied",
        "timestamp": datetime.utcnow().isoformat()
    })
    req.approval_history = json.dumps(history)

    req.status = "Rejected"
        # Get denial reason from the form
    reason = request.form.get("denial_reason")
    req.denial_reason = reason

    req.current_approver_id = None

    email_subject = f"Your {req.request_type} Request Has Been Denied"
    email_body = f"""
    <h2>Request Denied</h2>
    <p>We regret to inform you that your {req.request_type} request has been denied.</p>
    <p><strong>Denied By:</strong> {current_user.first_name}</p>
    <p><strong>Date Denied:</strong> {datetime.utcnow().strftime('%Y-%m-%d')}</p>
    <p>If you have any questions about this decision, please contact your manager directly.</p>
    <p>You can log in to the system to view the details of your request.</p>
    """
    send_email(employee.email, email_subject, email_body)

    db.session.commit()
    flash('Request denied.', 'info')
    return redirect(url_for('views.home'))

@views.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if not current_user.first_login:
        return redirect(url_for('views.home'))

    form = ChangePasswordForm()
    if form.validate_on_submit():
        if check_password_hash(current_user.password, form.current_password.data):
            current_user.password = generate_password_hash(form.new_password.data)
            current_user.first_login = False  #  mark as completed
            db.session.commit()
            flash('Password updated successfully.', 'success')
            return redirect(url_for('views.home'))
        else:
            flash('Current password is incorrect.', 'danger')

    return render_template('change_password.html', form=form)

    from flask import session

@views.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        bg_color = request.form.get('bg_color')
        session['bg_color'] = bg_color
        flash('Settings updated!', 'success')
        return redirect(url_for('views.settings'))

    return render_template('settings.html', user=current_user)

@views.route('/admin/requests')
@login_required
def admin_requests():
    if current_user.role != 'admin':
        return redirect(url_for('home'))

    requests = Request.query.order_by(Request.created_at.desc()).all()
    return render_template('admin_requests.html', requests=requests)



def send_email(to, subject, body):
    """Send an email using the email_utils module"""
    from .email_utils import send_email as send_mail
    try:
        email_sent = send_mail(subject, [to], body)
        if not email_sent:
            print(f"[Mock Email] To: {to}, Subject: {subject}, Body: {body}")
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        print(f"[Mock Email] To: {to}, Subject: {subject}, Body: {body}")

@views.route('/withdraw_request/<int:request_id>', methods=['POST'])
@login_required
def withdraw_request(request_id):
    req = Request.query.get_or_404(request_id)

    if req.user_id != current_user.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for('views.home'))

    if req.status != "Pending":
        flash("Cannot withdraw a request that has already been processed.", "warning")
        return redirect(url_for('views.my_requests'))

    req.status = "Withdrawn"
    db.session.commit()
    flash("Request successfully withdrawn.", "success")
    return redirect(url_for('views.my_requests'))

