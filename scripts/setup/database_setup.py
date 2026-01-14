"""
Database Setup and Initialization

This module provides functionality to set up and initialize the database
for the FMCG data processing project.
"""

import os
import subprocess
import sys
import time


def check_docker_containers():
    """Check if required Docker containers are running."""
    print("Checking Docker containers status...")

    try:
        result = subprocess.run(
            ["docker", "ps"], capture_output=True, text=True, check=True
        )

        lines = result.stdout.strip().split("\n")
        if len(lines) <= 1:  # Only header line
            print("No containers are running")
            return False

        # Check for our containers
        neo4j_running = any("food_demand_neo4j" in line for line in lines)

        print(f"Neo4j container: {'RUNNING' if neo4j_running else 'NOT RUNNING'}")

        return neo4j_running

    except subprocess.CalledProcessError as e:
        print(f"Error checking Docker containers: {e}")
        return False
    except FileNotFoundError:
        print("Docker is not installed or not in PATH")
        return False


def start_docker_containers():
    """Start Docker containers using docker-compose."""
    print("Starting Docker containers...")

    try:
        # Change to project directory
        project_dir = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        # Start containers
        result = subprocess.run(
            ["docker-compose", "up", "-d"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=True,
        )

        print("Docker containers started successfully")
        print("Waiting for containers to be ready...")

        # Wait for PostgreSQL to be ready
        time.sleep(10)

        return True

    except subprocess.CalledProcessError as e:
        print(f"Error starting Docker containers: {e}")
        print(f"STDOUT: {e.stdout}")
        print(f"STDERR: {e.stderr}")
        return False
    except FileNotFoundError:
        print("docker-compose is not installed or not in PATH")
        return False


def stop_docker_containers():
    """Stop Docker containers."""
    print("Stopping Docker containers...")

    try:
        project_dir = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

        result = subprocess.run(
            ["docker-compose", "down"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            check=True,
        )

        print("Docker containers stopped successfully")
        return True

    except subprocess.CalledProcessError as e:
        print(f"Error stopping Docker containers: {e}")
        return False


def restart_docker_containers():
    """Restart Docker containers."""
    print("Restarting Docker containers...")

    if not stop_docker_containers():
        return False

    time.sleep(2)

    if not start_docker_containers():
        return False

    return True


def test_neo4j_connection():
    """Test Neo4j connectivity."""
    print("Testing Neo4j connection...")

    try:
        from neo4j import GraphDatabase

        # Neo4j configuration
        neo4j_uri = "bolt://localhost:7687"
        neo4j_auth = ("neo4j", "password123")

        driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)
        driver.verify_connectivity()

        # Get Neo4j version
        with driver.session() as session:
            result = session.run(
                "CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition"
            )
            record = result.single()
            if record:
                print("Neo4j connection successful!")
                print(f"Database: {record['name']}")
                print(f"Version: {record['versions'][0]}")
                print(f"Edition: {record['edition']}")

        driver.close()
        return True

    except Exception as e:
        print(f"Neo4j connection failed: {e}")
        print("Make sure Neo4j container is running and accessible.")
        return False


def check_neo4j_schema():
    """Check Neo4j schema and data."""
    print("Checking Neo4j schema and data...")

    try:
        from neo4j import GraphDatabase

        neo4j_uri = "bolt://localhost:7687"
        neo4j_auth = ("neo4j", "password123")

        driver = GraphDatabase.driver(neo4j_uri, auth=neo4j_auth)

        with driver.session() as session:
            # Count nodes
            result = session.run("MATCH (n) RETURN count(n) as node_count")
            node_count = result.single()["node_count"]
            print(f"Total nodes: {node_count:,}")

            # Count relationships
            result = session.run("MATCH ()-[r]->() RETURN count(r) as rel_count")
            rel_count = result.single()["rel_count"]
            print(f"Total relationships: {rel_count:,}")

            if node_count == 0:
                print("Neo4j is empty. Ready for data loading.")
            else:
                print("Neo4j already has data.")

        driver.close()
        return True

    except Exception as e:
        print(f"Error checking Neo4j schema: {e}")
        return False


def full_setup():
    """Perform complete Neo4j setup."""
    print("=" * 50)
    print("NEO4J SETUP AND INITIALIZATION")
    print("=" * 50)

    # Check containers
    if not check_docker_containers():
        print("Starting Neo4j container...")
        if not start_docker_containers():
            print("Failed to start Neo4j container. Aborting setup.")
            return False
    else:
        print("Neo4j container is already running.")

    # Wait for Neo4j to be ready
    print("Waiting for Neo4j to be ready...")
    time.sleep(10)

    # Test connection
    if not test_neo4j_connection():
        print("Neo4j connection test failed.")
        return False

    # Check schema
    if not check_neo4j_schema():
        print("Neo4j schema check failed.")
        return False

    print("=" * 50)
    print("NEO4J SETUP COMPLETED SUCCESSFULLY!")
    print("=" * 50)
    print("Ready for data loading.")
    print("Neo4j Browser: http://localhost:7474")
    print("Username: neo4j, Password: password123")

    return True


if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "start":
            start_docker_containers()
        elif command == "stop":
            stop_docker_containers()
        elif command == "restart":
            restart_docker_containers()
        elif command == "test":
            test_neo4j_connection()
        elif command == "check":
            check_docker_containers()
        else:
            print("Usage: python database_setup.py [start|stop|restart|test|check]")
            print("Or run without arguments for full setup")
    else:
        full_setup()
