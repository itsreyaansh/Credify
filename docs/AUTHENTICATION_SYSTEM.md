# Advanced Authentication & Security System for SIH 2025

## Overview

The Credify Certificate Verification Platform implements a comprehensive three-tier admin system with advanced security features specifically designed for the Smart India Hackathon 2025. This system ensures robust security while maintaining ease of use for different stakeholder levels.

## Three-Tier Admin System

### 1. Central Administrator (central_admin)
**Authority Level**: UGC/AICTE/Ministry Level
- **Full system access** across all states and institutions
- **Permissions**:
  - `system.full_access` - Complete system control
  - `users.manage_all` - Manage all users nationwide
  - `institutions.manage_all` - Oversee all institutions
  - `analytics.view_all` - Access nationwide analytics
  - `fraud.investigate` - Investigate fraud cases nationally
  - `policies.manage` - Configure system policies
  - `integrations.configure` - Manage external integrations
  - `security.audit` - Access security logs and events
  - `reports.system_wide` - Generate system-wide reports

### 2. State Administrator (state_admin)
**Authority Level**: State Education Department Level
- **State-specific access** limited to assigned state
- **Permissions**:
  - `users.manage_state` - Manage users within state
  - `institutions.manage_state` - Oversee state institutions
  - `analytics.view_state` - Access state-level analytics
  - `fraud.investigate_state` - Investigate fraud within state
  - `reports.state_level` - Generate state reports
  - `certificates.verify_state` - State-level certificate verification

### 3. Issuer Administrator (issuer_admin)
**Authority Level**: University/College Level
- **Institution-specific access** limited to own organization
- **Permissions**:
  - `certificates.manage_own` - Manage own certificates
  - `users.manage_institution` - Manage institution users
  - `analytics.view_institution` - View institutional analytics
  - `reports.institution_level` - Generate institutional reports
  - `fraud.report` - Report fraud cases

### 4. Public User (public_user)
**Authority Level**: General Public
- **Basic verification access**
- **Permissions**:
  - `certificates.verify` - Verify certificates
  - `certificates.upload_personal` - Upload personal certificates
  - `profile.manage_own` - Manage own profile

## Advanced Security Features

### 1. Multi-Factor Authentication (MFA)
- **Mandatory for admin users** (central_admin, state_admin)
- **TOTP-based** using standard authenticator apps
- **Backup codes** provided for recovery
- **QR code generation** for easy setup
- **Time-window validation** with configurable tolerance

### 2. Enhanced Password Security
- **Minimum 12 characters** with complexity requirements
- **Common password detection** prevents weak passwords
- **Password aging** with 90-day expiration policy
- **Password history** prevents reuse of last 5 passwords
- **Secure hashing** using bcrypt with salt

### 3. Account Security & Monitoring
- **Rate limiting** prevents brute force attacks
- **Account lockout** after 5 failed attempts (30-minute duration)
- **Session management** with configurable timeouts
- **IP tracking** for suspicious activity detection
- **Comprehensive audit logging** of all security events

### 4. Advanced Session Management
- **JWT-based authentication** with access/refresh token pairs
- **Session tracking** with IP and user agent validation
- **Concurrent session limits** (configurable per user)
- **Automatic session expiry** based on inactivity
- **Secure token storage** with proper encryption

### 5. Security Monitoring & Analytics
- **Real-time security scoring** (0-100 scale)
- **Threat detection** with risk level classification
- **Security event logging** with detailed audit trails
- **Automated security recommendations** based on user behavior
- **Failed attempt tracking** with escalation procedures

## API Endpoints

### Authentication Endpoints

#### Basic Authentication
- `POST /api/auth/register` - Standard user registration
- `POST /api/auth/login` - Basic user login
- `POST /api/auth/logout` - User logout
- `POST /api/auth/refresh` - Token refresh

#### Advanced Authentication (SIH 2025)
- `POST /api/auth/register-advanced` - Role-based registration
- `POST /api/auth/login-advanced` - Enhanced login with 2FA
- `POST /api/auth/setup-2fa` - Initialize 2FA setup
- `POST /api/auth/verify-2fa` - Verify 2FA configuration

#### User Management
- `GET /api/auth/profile` - Get user profile
- `GET /api/auth/me` - Current user information
- `PUT /api/auth/profile` - Update profile
- `POST /api/auth/change-password` - Change password

#### Security & Monitoring
- `GET /api/auth/security-status` - Comprehensive security status
- `GET /api/auth/permissions` - User permissions and capabilities
- `GET /api/auth/roles` - Available roles and permissions

#### Admin Endpoints
- `GET /api/auth/admin/users` - List users (role-based filtering)
- `POST /api/auth/users/{user_id}/activate` - Activate user account
- `POST /api/auth/users/{user_id}/deactivate` - Deactivate user account
- `GET /api/auth/security/events` - Security event logs (central admin)
- `GET /api/auth/security/policies` - Current security policies

## Security Policies

### Password Policy
```json
{
  "min_length": 12,
  "require_uppercase": true,
  "require_lowercase": true,
  "require_numbers": true,
  "require_symbols": true,
  "max_age_days": 90,
  "history_count": 5,
  "common_passwords_check": true
}
```

### Account Lockout Policy
```json
{
  "max_failed_attempts": 5,
  "lockout_duration_minutes": 30,
  "escalation_thresholds": [3, 5, 10]
}
```

### Session Policy
```json
{
  "max_duration_hours": 8,
  "idle_timeout_minutes": 30,
  "concurrent_sessions_limit": 3,
  "require_reauth_for_sensitive": true
}
```

### MFA Policy
```json
{
  "required_for_admin": true,
  "backup_codes_count": 10,
  "totp_window": 30
}
```

## Implementation Details

### Database Schema Extensions
The User model has been enhanced with additional security fields:

```sql
-- Additional security fields
failed_login_attempts INTEGER DEFAULT 0,
last_failed_attempt TIMESTAMP,
password_changed_at TIMESTAMP,
security_settings JSONB DEFAULT '{}',
login_count INTEGER DEFAULT 0,

-- 2FA fields (stored in security_settings JSON)
-- 2fa_secret (encrypted)
-- 2fa_enabled BOOLEAN
-- backup_codes (hashed array)
```

### Service Architecture
- **AdvancedAuthService**: Core authentication logic
- **SecurityEvent**: Audit logging system
- **AuthResult**: Standardized response format
- **Role-based middleware**: Permission enforcement
- **Rate limiting**: Attack prevention

### Security Event Types
- `user_registered` - New user registration
- `user_login_success` - Successful login
- `authentication_failed` - Failed login attempt
- `rate_limit_exceeded` - Too many requests
- `locked_account_access` - Access to locked account
- `2fa_enabled` - Two-factor authentication enabled
- `token_refreshed` - Token refresh operation
- `user_logout` - User logout
- `password_changed` - Password change
- `security_policy_violation` - Policy violation detected

## Usage Examples

### Advanced Registration
```python
# Register state admin
registration_data = {
    "full_name": "State Admin Name",
    "email": "admin@statedu.gov.in",
    "password": "SecurePassword123!",
    "role": "state_admin",
    "state_code": "MH",
    "registration_type": "admin_invite"
}

response = await register_user_advanced(registration_data)
```

### Advanced Login with 2FA
```python
# Initial login
login_data = {
    "email": "admin@statedu.gov.in",
    "password": "SecurePassword123!"
}

response = await login_user_advanced(login_data)

if response.requires_2fa:
    # Provide TOTP code
    login_data["totp_code"] = "123456"
    response = await login_user_advanced(login_data)
```

### Permission Checking
```python
# Check if user can manage state users
@require_permissions("users.manage_state")
async def manage_state_users(current_user):
    # Function implementation
    pass

# Check specific role
@require_role("central_admin", "state_admin")
async def admin_only_function(current_user):
    # Function implementation
    pass
```

## Security Best Practices

### For Administrators
1. **Enable 2FA immediately** upon account creation
2. **Use strong, unique passwords** (12+ characters)
3. **Regular password changes** (every 90 days)
4. **Monitor security status** regularly
5. **Review audit logs** for suspicious activity
6. **Limit concurrent sessions** to necessary minimum
7. **Use secure networks** for admin access

### For System Integration
1. **Validate all inputs** at API level
2. **Implement rate limiting** on all endpoints
3. **Log security events** comprehensively
4. **Monitor failed attempts** and unusual patterns
5. **Keep security libraries updated**
6. **Encrypt sensitive data** at rest and in transit
7. **Regular security assessments** and penetration testing

## Troubleshooting

### Common Issues

#### Account Locked
- **Cause**: Too many failed login attempts
- **Resolution**: Wait 30 minutes or contact admin for unlock
- **Prevention**: Ensure correct credentials and enable 2FA

#### 2FA Not Working
- **Cause**: Time synchronization issues
- **Resolution**: Sync device time or use backup codes
- **Prevention**: Keep backup codes secure and accessible

#### Token Expired
- **Cause**: Session timeout or token expiry
- **Resolution**: Use refresh token to get new access token
- **Prevention**: Implement automatic token refresh

#### Permission Denied
- **Cause**: Insufficient role or permissions
- **Resolution**: Contact admin for role upgrade
- **Prevention**: Verify required permissions before API calls

## Monitoring Dashboard

### Security Metrics
- **Active Sessions**: Real-time session count
- **Failed Attempts**: Last 24 hours
- **Security Score**: Average user security score
- **2FA Adoption**: Percentage of admin users with 2FA
- **Policy Violations**: Recent security policy violations

### Alerts & Notifications
- **High-Risk Events**: Critical security incidents
- **Account Lockouts**: Automatic lockout notifications
- **Policy Violations**: Security policy breaches
- **Suspicious Activity**: Unusual access patterns
- **System Health**: Authentication service status

This advanced authentication system provides enterprise-grade security suitable for a national certificate verification platform while maintaining usability for all stakeholder levels.
