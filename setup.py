from setuptools import setup, find_packages

setup(
    name="nss",
    version="0.1.0",
    description="AWS Network & Security Solutions CLI",
    packages=find_packages(),
    install_requires=[
        "boto3>=1.34.0",
        "click>=8.1.0",
        "rich>=13.7.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "nss=nss.cli:main",
        ],
    },
    python_requires=">=3.9",
)
