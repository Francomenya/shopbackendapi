from flask import *
import pymysql
from flask import CORS

# below we create a flask based application
app = Flask(__name__)
CORS(app)

# Below is the signup route
@app.route("/api/signup", methods=["POST"])
def signup():
    username = request.form["username"]
    password = request.form["password"]
    email = request.form["email"]
    phone = request.form["phone"]

    # create a connection to the db
    connection = pymysql.connect(
        host="mysql-francisomenya.alwaysdata.net",
        user="francisomenya",
        password="modcom2026",
        database="francisomenya_shopbackendapi")

    # create a cursor that enables you to execute sql query
    cursor = connection.cursor()

    # structure the sql for inserting data to the users table
    sql = "insert into users(username, password, email, phone) values (%s, %s, %s, %s)"

    # store the data received from the insomnia to a tuple
    data = (username, password, email, phone)

    # by use of the cursor, execute the sql 
    cursor.execute(sql, data)

    # commit the changes to the database
    connection.commit()

    # after a successfull registration, give a response back
    return jsonify({"message" : "User registered successfully"})

    
@app.route("/api/signin", methods=["POST"])
def signin():
    email = request.form["email"]
    password = request.form["password"]

    # connect to the db (DictCursor returns each row as a dictionary)
    connection = pymysql.connect(
            host="mysql-francisomenya.alwaysdata.net",
            user="francisomenya",
            password="modcom2026",
            database="francisomenya_shopbackendapi")
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # look for a user with this email and password
    sql = "select * from users where email = %s and password = %s"
    cursor.execute(sql, (email, password))

    # fetchone returns one matching row, or None if there is no match
    user = cursor.fetchone()
    connection.close()

    if user is None:
        return jsonify({"message": "login unsuccessful. Please try again"}), 401

    # never send the password back to the client
    user.pop("password", None)

    return jsonify({"message": "login successful", "user": user})


import os
import uuid
from werkzeug.utils import secure_filename

# folder where product images are saved (created automatically if missing)
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/api/addproduct", methods=["POST"])
def addproduct():
    # text fields come from request.form, the image comes from request.files
    product_name = request.form["product_name"]
    product_description = request.form["product_description"]
    product_cost = request.form["product_cost"]
    product_photo = request.files["product_photo"]

    # make sure a valid image was sent
    if product_photo.filename == "" or not allowed_file(product_photo.filename):
        return jsonify({"message": "Please upload a valid image (png, jpg, jpeg, gif or webp)"}), 400

    # give the file a unique, safe name so two uploads never overwrite each other
    extension = product_photo.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}_{secure_filename(product_photo.filename)}"
    product_photo.save(os.path.join(UPLOAD_FOLDER, filename))

    # create a connection to the db
    connection = pymysql.connect(
            host="mysql-francisomenya.alwaysdata.net",
            user="francisomenya",
            password="modcom2026",
            database="francisomenya_shopbackendapi")
    cursor = connection.cursor()

    sql = "insert into product_details(product_name, product_description, product_cost, product_photo) values (%s, %s, %s, %s)"
    data = (product_name, product_description, product_cost, filename)

    cursor.execute(sql, data)
    connection.commit()
    connection.close()

    return jsonify({"message": "Product added successfully"})


@app.route("/api/getproducts", methods=["GET"])
def getproducts():
    # connect to the db (DictCursor returns each row as a key-value dictionary)
    connection = pymysql.connect(
            host="mysql-francisomenya.alwaysdata.net",
            user="francisomenya",
            password="modcom2026",
            database="francisomenya_shopbackendapi")
    cursor = connection.cursor()

    cursor.execute("select * from product_details")
    products = cursor.fetchall()
    connection.close()

    # if the table is empty, tell the client
    if not products:
        return jsonify({"message": "No products found", "products": []})

    return jsonify({"products": products})


# Mpesa Payment Route 
import requests
import datetime
import base64
from requests.auth import HTTPBasicAuth

@app.route('/api/mpesa_payment', methods=['POST'])
def mpesa_payment():
    if request.method == 'POST':
        # Extract POST Values sent
        amount = request.form['amount']
        phone = request.form['phone']

        # Provide consumer_key and consumer_secret provided by safaricom
        consumer_key = "GTWADFxIpUfDoNikNGqq1C3023evM6UH"
        consumer_secret = "amFbAoUByPV2rM5A"

        # Authenticate Yourself using above credentials to Safaricom Services, and Bearer Token this is used by safaricom for security identification purposes - Your are given Access
        api_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"  # AUTH URL
        # Provide your consumer_key and consumer_secret 
        response = requests.get(api_URL, auth=HTTPBasicAuth(consumer_key, consumer_secret))
        # Get response as Dictionary
        data = response.json()
        # Retrieve the Provide Token
        # Token allows you to proceed with the transaction
        access_token = "Bearer" + ' ' + data['access_token']

        #  GETTING THE PASSWORD
        timestamp = datetime.datetime.today().strftime('%Y%m%d%H%M%S')  # Current Time
        passkey = 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919'  # Passkey(Safaricom Provided)
        business_short_code = "174379"  # Test Paybile (Safaricom Provided)
        # Combine above 3 Strings to get data variable
        data = business_short_code + passkey + timestamp
        # Encode to Base64
        encoded = base64.b64encode(data.encode())
        password = encoded.decode()

        # BODY OR PAYLOAD
        payload = {
            "BusinessShortCode": "174379",
            "Password":password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,  # use 1 when testing
            "PartyA": phone,  # change to your number
            "PartyB": "174379",
            "PhoneNumber": phone,
            "CallBackURL": "https://coding.co.ke/api/confirm.php",
            "AccountReference": "SokoGarden Online",
            "TransactionDesc": "Payments for Products"
        }

        # POPULAING THE HTTP HEADER, PROVIDE THE TOKEN ISSUED EARLIER
        headers = {
            "Authorization": access_token,
            "Content-Type": "application/json"
        }

        # Specify STK Push  Trigger URL
        url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"  
        # Create a POST Request to above url, providing headers, payload 
        # Below triggers an STK Push to the phone number indicated in the payload and the amount.
        response = requests.post(url, json=payload, headers=headers)
        print(response.text) # 
        # Give a Response
        return jsonify({"message": "An MPESA Prompt has been sent to Your Phone, Please Check & Complete Payment"})




# app.run(debug=True)
# run the application