#!/usr/bin/env python3
"""MCP server for NFS file copy operations."""

import os
import shutil
from pathlib import Path

from mcp.server.fastmcp import FastMCP

NFS_MOUNT_PATH = Path(os.environ.get("NFS_MOUNT_PATH", "/mnt/nfs"))

mcp = FastMCP("nfs-file-copy")


def _resolve_nfs_path(relative_path: str) -> Path:
    """Resolve and validate an NFS-relative path, blocking path traversal."""
    nfs_root = NFS_MOUNT_PATH.resolve()
    resolved = (NFS_MOUNT_PATH / relative_path).resolve()
    if not str(resolved).startswith(str(nfs_root)):
        raise ValueError(
            f"Path '{relative_path}' escapes NFS mount boundary: {NFS_MOUNT_PATH}"
        )
    return resolved


@mcp.tool()
def nfs_status() -> str:
    """Check if the NFS share is mounted and accessible."""
    mount = NFS_MOUNT_PATH
    if not mount.exists():
        return f"Mount point does not exist: {mount}"

    is_mount = mount.is_mount()
    readable = os.access(mount, os.R_OK)
    writable = os.access(mount, os.W_OK)

    nfs_entry = ""
    try:
        with open("/proc/mounts") as f:
            for line in f:
                if str(mount) in line and "nfs" in line.lower():
                    nfs_entry = f"\nMount entry: {line.strip()}"
                    break
    except OSError:
        pass

    return (
        f"NFS path : {mount}\n"
        f"Mounted  : {is_mount}\n"
        f"Readable : {readable}\n"
        f"Writable : {writable}"
        f"{nfs_entry}"
    )


@mcp.tool()
def list_nfs_files(path: str = "") -> str:
    """
    List files and directories on the NFS share.

    Args:
        path: Path relative to the NFS mount root. Defaults to the mount root.
    """
    try:
        target = _resolve_nfs_path(path)
    except ValueError as e:
        return f"Error: {e}"

    if not target.exists():
        return f"Path does not exist: {path or NFS_MOUNT_PATH}"
    if not target.is_dir():
        return f"Not a directory: {path}"

    try:
        entries = sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name))
        if not entries:
            return f"Directory is empty: {target}"

        lines = [f"Contents of {target}:"]
        for entry in entries:
            if entry.is_dir():
                lines.append(f"  [DIR ] {entry.name}/")
            else:
                size = entry.stat().st_size
                lines.append(f"  [FILE] {entry.name}  ({size} bytes)")

        return "\n".join(lines)
    except PermissionError:
        return f"Permission denied: {target}"
    except OSError as e:
        return f"Error listing directory: {e}"


@mcp.tool()
def copy_to_nfs(source_path: str, dest_path: str, overwrite: bool = False) -> str:
    """
    Copy a local file or directory into the NFS share.

    Args:
        source_path: Absolute local path of the file or directory to copy.
        dest_path: Destination path relative to the NFS mount
                   (e.g. 'backups/report.pdf').
        overwrite: Overwrite if the destination already exists.
    """
    source = Path(source_path)
    if not source.exists():
        return f"Source does not exist: {source_path}"

    try:
        destination = _resolve_nfs_path(dest_path)
    except ValueError as e:
        return f"Error: {e}"

    if destination.exists() and not overwrite:
        return (
            f"Destination already exists: {destination}. "
            "Set overwrite=true to replace it."
        )

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(source, destination)
            return f"Directory copied: {source_path} -> {destination}"
        else:
            shutil.copy2(source, destination)
            size = destination.stat().st_size
            return f"File copied: {source_path} -> {destination} ({size} bytes)"
    except PermissionError as e:
        return f"Permission denied: {e}"
    except OSError as e:
        return f"Copy failed: {e}"


@mcp.tool()
def copy_from_nfs(nfs_path: str, dest_path: str, overwrite: bool = False) -> str:
    """
    Copy a file or directory from the NFS share to a local path.

    Args:
        nfs_path: Path relative to the NFS mount of the source file/directory.
        dest_path: Absolute local destination path.
        overwrite: Overwrite if the destination already exists.
    """
    try:
        source = _resolve_nfs_path(nfs_path)
    except ValueError as e:
        return f"Error: {e}"

    if not source.exists():
        return f"Source does not exist on NFS: {nfs_path}"

    destination = Path(dest_path)
    if destination.exists() and not overwrite:
        return (
            f"Destination already exists: {dest_path}. "
            "Set overwrite=true to replace it."
        )

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(source, destination)
            return f"Directory copied from NFS: {source} -> {dest_path}"
        else:
            shutil.copy2(source, destination)
            size = destination.stat().st_size
            return f"File copied from NFS: {source} -> {dest_path} ({size} bytes)"
    except PermissionError as e:
        return f"Permission denied: {e}"
    except OSError as e:
        return f"Copy failed: {e}"


@mcp.tool()
def delete_nfs_file(nfs_path: str, recursive: bool = False) -> str:
    """
    Delete a file or directory from the NFS share.

    Args:
        nfs_path: Path relative to the NFS mount of the item to delete.
        recursive: Delete non-empty directories recursively.
    """
    try:
        target = _resolve_nfs_path(nfs_path)
    except ValueError as e:
        return f"Error: {e}"

    if not target.exists():
        return f"Path does not exist on NFS: {nfs_path}"

    try:
        if target.is_dir():
            if recursive:
                shutil.rmtree(target)
                return f"Directory deleted (recursive): {target}"
            target.rmdir()
            return f"Empty directory deleted: {target}"
        else:
            target.unlink()
            return f"File deleted: {target}"
    except OSError as e:
        return f"Delete failed: {e}"


@mcp.tool()
def move_on_nfs(source_nfs_path: str, dest_nfs_path: str, overwrite: bool = False) -> str:
    """
    Move or rename a file/directory within the NFS share.

    Args:
        source_nfs_path: Source path relative to the NFS mount.
        dest_nfs_path: Destination path relative to the NFS mount.
        overwrite: Overwrite if destination already exists.
    """
    try:
        source = _resolve_nfs_path(source_nfs_path)
        destination = _resolve_nfs_path(dest_nfs_path)
    except ValueError as e:
        return f"Error: {e}"

    if not source.exists():
        return f"Source does not exist on NFS: {source_nfs_path}"

    if destination.exists() and not overwrite:
        return (
            f"Destination already exists: {destination}. "
            "Set overwrite=true to replace it."
        )

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        return f"Moved: {source} -> {destination}"
    except PermissionError as e:
        return f"Permission denied: {e}"
    except OSError as e:
        return f"Move failed: {e}"


@mcp.tool()
def create_nfs_dir(path: str, exist_ok: bool = True) -> str:
    """
    Create a directory on the NFS share.

    Args:
        path: Path relative to the NFS mount to create (parents created automatically).
        exist_ok: Don't error if the directory already exists.
    """
    try:
        target = _resolve_nfs_path(path)
    except ValueError as e:
        return f"Error: {e}"
    try:
        target.mkdir(parents=True, exist_ok=exist_ok)
        return f"Directory created: {target}"
    except FileExistsError:
        return f"Already exists: {target}"
    except PermissionError as e:
        return f"Permission denied: {e}"
    except OSError as e:
        return f"Failed: {e}"


@mcp.tool()
def write_nfs_file(path: str, content: str, overwrite: bool = False, encoding: str = "utf-8") -> str:
    """
    Create or overwrite a text file on the NFS share.

    Args:
        path: Destination path relative to the NFS mount.
        content: Text content to write to the file.
        overwrite: Overwrite if the file already exists.
        encoding: Text encoding (default utf-8).
    """
    try:
        target = _resolve_nfs_path(path)
    except ValueError as e:
        return f"Error: {e}"
    if target.exists() and not overwrite:
        return (
            f"File already exists: {target}. "
            "Set overwrite=true to replace it."
        )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding=encoding)
        return f"File written: {target} ({target.stat().st_size} bytes)"
    except PermissionError as e:
        return f"Permission denied: {e}"
    except OSError as e:
        return f"Write failed: {e}"


if __name__ == "__main__":
    mcp.run()
