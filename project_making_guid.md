#make directory
mkdir ATM-CashIQ
cd ATM-CashIQ
code .

#check version 
python --version
git --version
mysql --version

#Create virtual environment
python -m venv .venv

#Activate environment
.\.venv\Scripts\Activate.ps1

#Upgrade pip
python -m pip install --upgrade pip

#create cript that make all neccessory file/folder structure initially
setup_project.py

##then run 
python setup_project.py

#Create requirements file that contain all python package
requirements.txt

##after creating requirements.txt file run this
pip install -r requirements.txt

#check if all requirement packege installed or broken 
pip check

#Initialize Git repository
git init
git branch -M main
git add .
git commit -m "Initial ATM-CashIQ project setup"

#connect GitHub repository to local project
git remote add origin https://github.com/shekhar8080/ATM-CashIQ.git
git push -u origin main

#If you want to remove all files from staging
git restore --staged .

#Command
#1. Generate synthetic data
python main.py generate

#2. Load data into MariaDB
python main.py etl

#3. Execute EDA
python main.py eda

#4. Execute all three modules
python main.py all
