# Neutron

### 1. Clone the Neutron git repository.
Clone the Neutron git repository [here](https://github.com/neutroninteractive/neutron) using the ssh link inside your Projects directory. Click on the green Code button and there you'll find the option to copy ssh link to clone the repo.

`git clone git@github.com:neutroninteractive/neutron.git`

### 2. Fork the repository into your local branch.
Fork the Neutron repository into your branch using the Fork button at the top right hand corner. It should ask you where to fork neutron: select your git username. 

### 3. Connect to your forked repository using the git add command.
Copy the ssh link from your cloned repo. Cd into your neutron directory and run

`git remote add <<your git username>> <<ssh link from your forked neutron>>`

### 4. Prune your database for Neutron.
Navigate to your Neutron directory from the terminal and make sure you're starting from a fresh new database.

NOTE: Be careful with the prune commands, they may remove volumes that are not currently running (think proton or positron). If your other databases are not running, you may skip this step.

`docker container prune`

`docker system prune`

`docker volume prune`

`docker-compose up -d`

### 5. Delete migrations and recreate them.

To delete migrations:

`find . -path "*/migrations/*.py" -not -name "__init__.py" -delete`

Activate pipenv shell and create new migrations:

`pipenv shell`

`pipenv install && pipenv install --dev`

`python manage.py makemigrations`

`python manage.py migrate_schemas`

`python manage.py create_org`

`python manage.py db_restore`

`python manage.py create_tenant_superuser`

### 6. Run loaddata on locations and tenant fixtures to populate db(this takes about 15 minutes)

`python manage.py loaddata locations-fixture.json`

### 7. PyCharm Django Configuration

To get to the interpreter do Pycharm Preferences -> Project -> Python Interpreter . Your interpreter path should look something like this Python 3.8 (neutron-BZX5NaLL) ~/.local/share/virtualenvs/neutron-BZX5NaLL/bin/python.
