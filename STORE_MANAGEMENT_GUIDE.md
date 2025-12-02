# Store Management Feature Guide

## Overview
The Store Management feature allows you to configure your store information and manage authorized personnel who can access the system data through QR codes.

## Features

### 1. **Store Information Management**
- Set up your store name
- Add contact information (phone, email)
- Configure logo path/URL
- Set store address

### 2. **Authorized Personnel Management**
- Add staff members, managers, or owners
- Assign roles to each person
- Generate unique access keys for each person
- Create QR codes for easy mobile access
- Activate/deactivate access without deleting accounts
- Track last access time

### 3. **QR Code Access System**
Each authorized person gets:
- A unique, secure access key
- A downloadable QR code
- Mobile-friendly access to the system

## Getting Started

### Installation
Make sure you have the required dependencies installed:

```bash
pip install qrcode[pil]>=7.4.2
```

Or install from requirements.txt:
```bash
pip install -r requirements.txt
```

### Accessing Store Management

1. Start the server:
   ```bash
   python server.py
   # or
   ./start_server.sh
   ```

2. Navigate to the dashboard at `http://localhost:5000`

3. Click the **🏪 Store** button in the navigation bar

## Using the Store Management Page

### Setting Up Store Information

1. Fill in the store details form:
   - **Store Name**: Your business name
   - **Phone**: Contact phone number
   - **Email**: Contact email address
   - **Logo Path**: Path to your logo file or URL
   - **Address**: Physical store address

2. Click **Save Store Information**

### Adding Authorized Personnel

1. Click the **+ Add Person** button

2. Fill in the person details:
   - **Name** (required): Full name of the person
   - **Email** (optional): Their email address
   - **Role** (optional): e.g., Manager, Staff, Owner, Security

3. Click **Add Person & Generate QR Code**

4. A unique access key will be generated and displayed

5. A QR code will be automatically created for the person

### Managing Personnel

For each authorized person, you can:

- **View QR Code**: The QR code is displayed on their card
- **Download QR Code**: Click the download button to save the QR code image
- **Copy Access Key**: Copy their unique access key to share via other methods
- **Activate/Deactivate**: Toggle their access status without deleting the account
- **Delete**: Permanently remove the person and revoke their access

## QR Code Access Flow

### For Authorized Personnel:

1. Scan the QR code with a mobile device

2. The QR code contains a unique access URL:
   ```
   http://your-server:5000/access/{access_key}
   ```

3. Upon scanning:
   - **Valid & Active**: Welcome page with access to dashboard
   - **Valid but Inactive**: Access deactivated message
   - **Invalid**: Access denied message

4. The system tracks their last access time

## Security Features

- **Unique Access Keys**: Each person gets a cryptographically secure access key (32 bytes)
- **Access Control**: Can activate/deactivate access without deleting accounts
- **Audit Trail**: Last access time is tracked for each person
- **Revocable Access**: Delete a person to immediately revoke their access

## Database Structure

### Store Data
- Store ID
- Name, logo, contact information
- Created and updated timestamps

### Authorized Persons Data
- Person ID
- Store association
- Name, email, role
- Unique access key
- QR code path
- Active status
- Last access timestamp

## API Endpoints

The following API endpoints are available:

- `POST /api/store/update` - Update store information
- `POST /api/store/add_person` - Add authorized person and generate QR code
- `POST /api/store/toggle_person` - Activate/deactivate person
- `POST /api/store/delete_person` - Delete authorized person
- `GET /store_qr/<person_id>` - Serve QR code image
- `GET /access/<access_key>` - Access page for QR code users

## File Locations

- **Store Database**: `data/store.db`
- **QR Codes**: `data/qr_codes/qr_{person_id}.png`
- **Main Database**: `data/database.db` (for person tracking)

## Tips

1. **Share QR Codes**: Download the QR code and share it via email, print it, or send it through messaging apps

2. **Multiple Access Methods**: Users can either scan the QR code OR use the access key directly in a URL

3. **Access Management**: Use the activate/deactivate feature for temporary access control without losing the person's data

4. **Backup**: Regularly backup the `data/` folder which contains all databases and QR codes

## Troubleshooting

### QR Code Not Generating
- Check that the `qrcode` library is installed: `pip install qrcode[pil]`
- Ensure the `data/qr_codes` directory has write permissions

### Access Key Not Working
- Verify the person's status is "Active"
- Check that the access key is complete (should be a long alphanumeric string)
- Ensure the server URL in the QR code matches your actual server address

### Store Information Not Saving
- Check server logs for any database errors
- Ensure the `data/` directory has write permissions
- Verify `store.db` database file is accessible

## Example Workflow

1. **Setup**: 
   - Navigate to Store Management
   - Fill in your store information
   - Save the information

2. **Add Manager**:
   - Click "+ Add Person"
   - Enter: Name: "John Smith", Email: "john@store.com", Role: "Manager"
   - Click "Add Person & Generate QR Code"
   - Note the access key shown

3. **Share Access**:
   - Download the QR code
   - Email it to John or print it
   - John scans it with his phone
   - He's directed to the welcome page and can click "View Dashboard"

4. **Manage Access**:
   - If John leaves temporarily, click "Deactivate"
   - When he returns, click "Activate"
   - If he leaves permanently, click "Delete"

## Support

For issues or questions:
1. Check the server logs for error messages
2. Verify all dependencies are installed
3. Ensure file permissions are correct
4. Check that the server is accessible at the configured host and port

