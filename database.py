import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    password="Sivadevi@44",         
    database="personal_records"    
)
cursor=db.cursor()
