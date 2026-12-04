# Git workflow
Branches: feature/frontend, feature/backend, feature/ml, feature/devops

    git switch main
    git pull
    git switch -c feature/ml        (first time only; later: git switch feature/ml)
    git add <your files>
    git commit -m "ml: add feature builder"
    git push -u origin feature/ml

Then open a Pull Request into main. Another member reviews and tests before merging.
Rules: your own account, small commits on the day you do the work, never push to main,
never commit .env or datasets.
