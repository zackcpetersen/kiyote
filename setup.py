#!/usr/bin/env python3.6

from setuptools import setup
from pipenv.project import Project
from pipenv.utils import convert_deps_to_pip
import os
import sys
import re
import subprocess


packages = []

package_dirs = [
    "accounts",
    "buyers",
    "caps",
    "clients",
    "contracts",
    "deliveries",
    "forms",
    "geos",
    "leads",
    "locations",
    "neutron",
    "organizations",
    "partners",
    "products",
    "search",
]

for pkgdir in package_dirs:
    for root, dirs, files in os.walk(pkgdir):
        if "__init__.py" in files:
            packages.append(re.sub("%[%A-z0-9_]+", "", root.replace("/", ".")))

is_build = len(sys.argv) > 1 and sys.argv[1] == "sdist"

print("IS BUILD BABAY 1  {}".format(is_build))

def get_version():
    # Skip VERSION.txt if building a package.
    if not is_build and os.path.exists("VERSION.txt"):
        with open("VERSION.txt") as ver_file:
            return ver_file.read()
    else:
        # Build version from latest tag.
        raw_git_branch = os.environ.get("GIT_BRANCH", "localbuild")
        branch_match = re.match("origin\/pull\/(\d+)/(.+)", raw_git_branch)
        if branch_match:
            gitbranch = "pull{}{}".format(branch_match.group(1), branch_match.group(2))
        else:
            gitbranch = os.path.basename(raw_git_branch)
        gitcommit = os.environ.get("GIT_COMMIT")
        if not gitcommit:
            gitcommit = subprocess.check_output("git rev-parse HEAD", shell=True)
            gitcommit.rstrip()
        gitdescribe = subprocess.check_output("git describe --tags", shell=True).decode(
            "utf-8"
        )
        gitdescribe.rstrip()
        buildnumber = os.environ.get("BUILD_NUMBER", "0")

        tagsearch = re.search("(.*)-(\d*)-(.*)", gitdescribe)
        if tagsearch:
            return "{}-c{}-build{}-{}-{}".format(
                tagsearch.group(1),
                tagsearch.group(2),
                buildnumber,
                gitbranch,
                gitcommit[0:8],
            )
        else:
            return "{}-build{}-{}-{}".format(
                gitdescribe, buildnumber, gitbranch, gitcommit[0:8]
            )


version = get_version()

# Write out VERSION.txt if building a package.
if is_build:
    print("IS BUILD BABAY 1  {}".format(is_build))

    with open("VERSION.txt", "w") as ver_txt:
        print("Saving version: {}".format(version))
        ver_txt.write(version)

job_url = os.environ.get("JOB_URL")
build_number = os.environ.get("BUILD_NUMBER")
if job_url and build_number:
    url = "{}{}/".format(job_url, build_number)
else:
    url = "https://github.com/neutroninteractive/neutron"

setup(
    name="Neutron",
    version=version,
    url=url,
    description="Neutron",
    author="Neutron",
    author_email="backend@neutroninteractive.com",
    include_package_data=True,
    packages=packages,
    install_requires=[
        "amqp==2.6.0; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3, 3.4'",
        "appdirs==1.4.4",
        "asgiref==3.2.10; python_version >= '3.5'",
        "billiard==3.6.3.0",
        "boto3==1.14.48",
        "celery==4.4.5",
        "certifi==2020.4.5.2",
        "chardet==3.0.4",
        "distlib==0.3.0",
        "django==3.0.7",
        "django-celery-beat==2.0.0",
        "django-cors-headers==3.4.0",
        "django-debug-toolbar==2.2",
        "django-js-asset==1.2.2",
        "django-mptt==0.11.0",
        "django-rest-auth==0.9.5",
        "django-storages==1.9.1",
        "django-tenants==3.1.0",
        "djangorestframework==3.11.0",
        "ElasticMock==1.5.1",
        "elasticsearch==7.8.0",
        "elasticsearch-dsl==7.2.1",
        "filelock==3.0.12",
        "flower==0.9.5",
        "freezegun==0.3.15",
        "future==0.18.2; python_version >= '2.6' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "humanize==0.5.1",
        "idna==2.9; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "kombu==4.6.10; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3, 3.4'",
        "pillow==7.1.2",
        "pipenv==2020.6.2",
        "psycopg2==2.8.5",
        "python-dateutil==2.8.1",
        "pytz==2020.1",
        "pyyaml==5.3.1",
        "redis==3.5.3",
        "requests==2.24.0",
        "six==1.15.0; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "sqlparse==0.3.1; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "tenant-schemas-celery==0.4.0",
        "tornado==6.0.4; python_full_version >= '3.5.2'",
        "uritemplate==3.0.1",
        "urllib3==1.25.9; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3, 3.4' and python_version < '4'",
        "vine==1.3.0; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "virtualenv==20.0.23; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
        "virtualenv-clone==0.5.4; python_version >= '2.7' and python_version not in '3.0, 3.1, 3.2, 3.3'",
    ],
)
