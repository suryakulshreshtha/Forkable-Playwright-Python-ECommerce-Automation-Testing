# A container that can run the whole test suite. Module 23 (optional) explains each line.
#
# NOT YET BUILT: the environment this repository was written in has no running Docker
# daemon, so this file has been written from Playwright's documentation but never built.
# Treat the first `docker build` as the test, and read Module 23, section 6, if it fails.
#
#   docker build -t forkmart-tests .
#   docker run --rm --init --ipc=host forkmart-tests

# The official image already contains Python, the browsers and the operating-system
# libraries they need. Its tag must match the Playwright version in requirements.txt
# (playwright==1.65.2), or Playwright cannot find the browsers.
FROM mcr.microsoft.com/playwright/python:v1.65.2-noble

WORKDIR /work

# A virtual environment keeps this project's packages apart from the image's own Python.
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy only requirements.txt first: Docker reuses the (slow) install layer for as long as
# this file has not changed, even when the tests have.
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

# What `docker run` does when you give no command.
CMD ["pytest", "-n", "auto"]
