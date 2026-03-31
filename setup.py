from setuptools import setup, find_packages

setup(
    name="openfisca-hampton",
    version="0.1.0",
    description="OpenFisca model for Hampton, VA municipal taxes and utility fees",
    long_description=open("README.md").read() if __import__("os").path.exists("README.md") else "",
    author="PPUVA — Peninsula People's Union of Virginia",
    author_email="info@ppuva.org",
    url="https://ppuva.org",
    packages=find_packages(),
    package_data={
        "openfisca_hampton": ["parameters/**/*.yaml"],
    },
    install_requires=[
        "openfisca-core>=40,<45",
    ],
    extras_require={
        "dev": ["pytest"],
    },
    python_requires=">=3.9",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "License :: OSI Approved :: GNU Affero General Public License v3",
        "Operating System :: POSIX",
        "Programming Language :: Python",
        "Topic :: Scientific/Engineering :: Information Analysis",
    ],
)
