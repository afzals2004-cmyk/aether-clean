# Aether Clean

**Aether Clean** is a premium, privacy-focused duplicate file scanner and storage manager for Windows. It helps you reclaim valuable disk space by identifying and organizing duplicate files with a beautiful, modern interface.

## 🚀 About the Project

Storage clutter is a common problem, but cleaning it shouldn't be a chore. **Aether Clean** transforms the tedious task of finding duplicate files into a visual and interactive experience. 

Unlike cloud-based tools, Aether Clean operates entirely **locally** on your machine, ensuring your personal files and data never leave your computer. It uses a Python-based scanning engine for performance and a modern React frontend for a seamless user experience.

## ✨ Key Features

*   **Smart Detection**: Find duplicates by name, size, and content hash (coming soon).
*   **Visual Analytics**: View interactive charts and graphs to understand your storage usage.
*   **Safety First**: Read-only scanning mode prevents accidental data loss; delete files safely via Windows Explorer.
*   **Privacy Focused**: 100% local processing. No internet connection required for scanning.
*   **Modern UI**: Built with React, Tailwind CSS, and Glassmorphism design principles.

## 🛠️ Tech Stack

*   **Frontend**: React, Vite, Tailwind CSS, Chart.js
*   **Backend**: Python, Flask
*   **Platform**: Windows

## 📦 Installation & Usage

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/afzals2004-cmyk/aether-clean.git
    cd aether-clean
    ```

2.  **Install Python Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Run the Application**:
    ```bash
    python web_viewer.py
    ```
    Or double-click `start_duplicate_scanner.bat`.

4.  **Open Dashboard**:
    Visit `http://localhost:5000` in your browser.

## 📄 License

This project is licensed under the MIT License.
