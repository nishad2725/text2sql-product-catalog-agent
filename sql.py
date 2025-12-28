import sqlite3

# connnect to the SQLite database
conn = sqlite3.connect('student.db')

# creating cursor object using the cursor() method
cursor = conn.cursor()

# creating table info   

table_info="""
CREATE TABLE IF NOT EXISTS student (
    NAME VARCHAR(100),
    CLASS VARCHAR(50),
    SECTION VARCHAR(25),
    MARKS INTEGER) ;
"""

cursor.execute(table_info)

# inserting data into the table
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('John Doe', '10', 'A', 95)")
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('Jane Smith', '11', 'B', 88)")
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('Alice Johnson', '9', 'C', 76)")
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('Bob Brown', '10', 'A', 92)")
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('Charlie Davis', '11', 'B', 85)")
cursor.execute("INSERT INTO student (NAME, CLASS, SECTION, MARKS) VALUES ('Diana Wilson', '9', 'C', 80)")
 

print("Table and data created successfully")

data= cursor.execute("SELECT * FROM student")   
for row in data:
    print(row)

# committing the changes
conn.commit()  
# closing the connection
conn.close()