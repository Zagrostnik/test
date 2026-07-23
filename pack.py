import os

# Папки и расширения, которые игнорируем
IGNORE_DIRS = {'node_modules', '.git', '.next', 'dist', 'build', 'coverage', '.idea', '.vscode'}
ALLOWED_EXT = {'.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss', '.json', '.py', '.php', '.sql', '.md'}

output_file = "FULL_PROJECT_CODE.txt"

with open(output_file, "w", encoding="utf-8") as outfile:
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in ALLOWED_EXT and file != output_file:
                path = os.path.join(root, file)
                outfile.write(f"\n\n{'='*50}\nFILE: {path}\n{'='*50}\n\n")
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as infile:
                        outfile.write(infile.read())
                except Exception as e:
                    outfile.write(f"Error reading file: {e}\n")

print(f"Готово! Весь код собран в файл {output_file}")