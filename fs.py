import os
import errno
from fuse import Operations, FuseOSError
from converter import png_to_jpg_bytes


class ConvertFS(Operations):

    def __init__(self, original_dir: str):
        self.original_dir = os.path.abspath(original_dir)
        print(f"[INIT] ФС запущена. Оригинальная папка: {self.original_dir}")

    def _real_path(self, partial: str) -> str:
        return os.path.join(self.original_dir, partial.lstrip('/'))

    def _is_virtual_jpg(self, path: str) -> bool:
        if not path.lower().endswith('.jpg'):
            return False
        png_path = self._real_path(path[:-4] + '.png')
        jpg_path = self._real_path(path)
        return os.path.exists(png_path) and not os.path.exists(jpg_path)

    def readdir(self, path, fh):
        print(f"[READDIR] ls вызван для пути: {path}")
        real_path = self._real_path(path)
        entries = ['.', '..']
        for name in os.listdir(real_path):
            entries.append(name)
            if name.lower().endswith('.png'):
                jpg_name = name[:-4] + '.jpg'
                if not os.path.exists(os.path.join(real_path, jpg_name)):
                    entries.append(jpg_name)
                    print(f"[READDIR] Добавляем виртуальный JPG: {jpg_name}")
        print(f"[READDIR] Отдаём список: {entries}")
        return entries

    def getattr(self, path, fh=None):
        if self._is_virtual_jpg(path):
            print(f"[GETATTR] Запрос метаданных виртуального JPG: {path} → берём от PNG")
            png_path = self._real_path(path[:-4] + '.png')
            st = os.lstat(png_path)
        else:
            real_path = self._real_path(path)
            if not os.path.exists(real_path):
                raise FuseOSError(errno.ENOENT)
            print(f"[GETATTR] Запрос метаданных реального файла: {path}")
            st = os.lstat(real_path)

        return {
            'st_atime': st.st_atime,
            'st_mtime': st.st_mtime,
            'st_ctime': st.st_ctime,
            'st_mode':  st.st_mode,
            'st_nlink': st.st_nlink,
            'st_size':  st.st_size,
            'st_uid':   st.st_uid,
            'st_gid':   st.st_gid,
        }

    def read(self, path, size, offset, fh):
        if self._is_virtual_jpg(path):
            print(f"[READ] Читают виртуальный JPG: {path}")
            print(f"[READ] Конвертируем PNG → JPG на лету...")
            png_path = self._real_path(path[:-4] + '.png')
            data = png_to_jpg_bytes(png_path)
            print(f"[READ] Конвертация готова, размер: {len(data)} байт. Отдаём кусок [{offset}:{offset+size}]")
            return data[offset:offset + size]

        print(f"[READ] Читают обычный файл: {path}, offset={offset}, size={size}")
        real_path = self._real_path(path)
        with open(real_path, 'rb') as f:
            f.seek(offset)
            return f.read(size)

    def write(self, path, data, offset, fh):
        print(f"[WRITE] Запись в файл: {path}, {len(data)} байт")
        real_path = self._real_path(path)
        with open(real_path, 'rb+') as f:
            f.seek(offset)
            f.write(data)
        return len(data)

    def mkdir(self, path, mode):
        print(f"[MKDIR] Создаём директорию: {path} → в {self._real_path(path)}")
        os.mkdir(self._real_path(path), mode)

    def rmdir(self, path):
        print(f"[RMDIR] Удаляем директорию: {path}")
        os.rmdir(self._real_path(path))

    def unlink(self, path):
        print(f"[UNLINK] Удаляем файл: {path}")
        os.unlink(self._real_path(path))

    def create(self, path, mode, fi=None):
        print(f"[CREATE] Создаём новый файл: {path}")
        real_path = self._real_path(path)
        return os.open(real_path, os.O_WRONLY | os.O_CREAT, mode)

    def open(self, path, flags):
        if self._is_virtual_jpg(path):
            print(f"[OPEN] Открывают виртуальный JPG: {path} (файла на диске нет)")
            return 0
        print(f"[OPEN] Открывают реальный файл: {path}")
        return os.open(self._real_path(path), flags)

    def release(self, path, fh):
        if self._is_virtual_jpg(path):
            return 0
        try:
            os.close(fh)
        except OSError:
            pass
        return 0

    def rename(self, old, new):
        print(f"[RENAME] Переименование: {old} → {new}")
        os.rename(self._real_path(old), self._real_path(new))

    def chmod(self, path, mode):
        os.chmod(self._real_path(path), mode)

    def chown(self, path, uid, gid):
        os.chown(self._real_path(path), uid, gid)

    def truncate(self, path, length, fh=None):
        print(f"[TRUNCATE] Обрезаем файл: {path} до {length} байт")
        with open(self._real_path(path), 'r+b') as f:
            f.truncate(length)

    def utimens(self, path, times=None):
        os.utime(self._real_path(path), times)

    def statfs(self, path):
        stv = os.statvfs(self._real_path(path))
        return {key: getattr(stv, key) for key in (
            'f_bavail', 'f_bfree', 'f_blocks', 'f_bsize',
            'f_favail', 'f_ffree', 'f_files', 'f_flag',
            'f_frsize', 'f_namemax'
        )}