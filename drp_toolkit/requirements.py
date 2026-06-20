import sys
import subprocess
import pkg_resources

def check_and_install_dependencies():
    requirements_file = "requirements.txt"
    try:
        with open(requirements_file, "r") as f:
            requirements = pkg_resources.parse_requirements(f.read())
    except FileNotFoundError:
        print(f"[Warning] {requirements_file} not found. Skipping dependency auto-install check.")
        return

    missing_packages = []
    for req in requirements:
        try:
            pkg_resources.require(str(req))
        except (pkg_resources.DistributionNotFound, pkg_resources.VersionConflict):
            missing_packages.append(req.project_name)

    if missing_packages:
        print(f"[*] Missing dependencies detected: {', '.join(missing_packages)}")
        print("[*] Installing missing dependencies via pip...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", requirements_file])
            print("[+] All dependencies successfully installed.")
        except subprocess.CalledProcessError as e:
            print(f"[-] Dependency installation failed: {e}")
            print("[-] Please install dependencies manually using: pip install -r requirements.txt")
            sys.exit(1)
    else:
        # All dependencies satisfied
        pass

if __name__ == "__main__":
    check_and_install_dependencies()
