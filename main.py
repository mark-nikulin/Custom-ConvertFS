import sys
import os
from fuse import FUSE
from fs import ConvertFS


def main():
    if len(sys.argv) != 3:
        print("Использование: python main.py <original_dir> <mount_point>")
        print("Пример:        python main.py ./original_dir ./mounted_dir")
        sys.exit(1)

    original_dir = sys.argv[1]
    mount_point = sys.argv[2]\

    if not os.path.isdir(original_dir):
        print(f"Ошибка: '{original_dir}' не существует или не является директорией")
        sys.exit(1)

    if not os.path.isdir(mount_point):
        print(f"Ошибка: '{mount_point}' не существует или не является директорией")
        sys.exit(1)

    print(f"Монтируем {original_dir} -> {mount_point}")

    FUSE(
        ConvertFS(original_dir),
        mount_point,
        foreground=True,
        nothreads=True,
    )


if __name__ == '__main__':
    main()
