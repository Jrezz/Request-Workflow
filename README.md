# Steps to Download and Test Code

## 1. Update and Upgrade the VM
```sh
sudo apt update && sudo apt upgrade -y
```

## 2. Install Required Dependencies
```sh
sudo apt install python3 python3-venv python3-pip git -y
```

## 3. Create a Project Directory
```sh
mkdir my_project && cd my_project
```

## 4. Create a Virtual Environment
```sh
python3 -m venv .venv
```

## 5. Activate the Virtual Environment
```sh
. .venv/bin/activate
```

## 6. Clone the GitHub Repository
```sh
git clone https://github.com/agodbole/BinaryBrains.git
cd BinaryBrains
```

## 7. Initialize the Git Repository
```sh
git init
```

## 8. Install Dependencies
```sh
pip install -r requirements.txt
```

## 9. Run the Project
To keep the application running in the background:
```sh
nohup flask run & micro main.py
```
Press `Ctrl + Q` to exit.

## 10. Access the Application
Open a browser and enter:
```
http://External.IP.Of.VM:8080/login
```

---

# Notes for Running the Application and Making Edits

- Create a new branch from the master branch.
- Edit the code in the branch.
- Commit the changes to the branch.
- Upload changes to the VM using:
  ```sh
  git pull origin <branch>
  ```
- Refresh the web page to see the updates.

---

# Restarting the Application After Model Changes

If changes are made to `models.py` and you need to restart the application:

### 1. Kill Running Flask Processes
```sh
ps -ux
kill -9 <processID>
```

### 2. Remove the Database Instance
```sh
rm -rf instance
```

### 3. Pull Updates and Restart Flask
```sh
git pull origin <branch>
nohup flask run & micro main.py
```

---

# Database Functionality Notes

- The database is currently local to each VM instance.
- Each user running the code will have an independent database.
- To use a shared database, configure a remote SQL instance and update the application settings accordingly.
- For simplicity and cost efficiency, the local SQLite database instance works fine for demos and testing.

