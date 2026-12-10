#!/usr/bin/env python3

import os
import shlex
import subprocess

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk, Gdk, Gio


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def notify(
        status="info",
        title="Notification",
        message="",
):
    """
    Send a desktop notification.

    status:
        info | success | warning | error
    """

    app_name = "multinerd's multitool"

    styles = {
        "info": {
            "urgency": "low",
            "icon": "dialog-information",
            "timeout": "3000",
        },

        "success": {
            "urgency": "normal",
            "icon": "dialog-positive",
            "timeout": "3000",
        },

        "warning": {
            "urgency": "normal",
            "icon": "dialog-warning",
            "timeout": "7000",
        },

        "error": {
            "urgency": "critical",
            "icon": "dialog-error",
            "timeout": "0",
        },
    }

    if status not in styles:
        raise ValueError(
            f"Invalid notification type: {status}"
        )

    style = styles[status]

    cmd = [
        "notify-send",
        f"--app-name={app_name}",
        f"--urgency={style['urgency']}",
        f"--expire-time={style['timeout']}",
        f"--icon={style['icon']}",
        title,
        message,
    ]

    try:
        subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
        )

    except FileNotFoundError:
        pass


def internal_notify(status, title, message):
    notify(status, title, message)


def combo(values):
    return Gtk.DropDown.new_from_strings(values)


def selected(combo):
    item = combo.get_selected_item()

    return item.get_string() if item else None


def create_video_filter():

    video_filter = Gtk.FileFilter()

    video_filter.set_name(
        "Video files"
    )

    # Common containers
    patterns = [
        "*.mkv",
        "*.mp4",
        "*.m4v",
        "*.avi",
        "*.mov",
        "*.webm",
        "*.wmv",
        "*.mpg",
        "*.mpeg",
        "*.m2v",
        "*.ts",
        "*.m2ts",
        "*.mts",
        "*.vob",
        "*.ogv",
        "*.flv",
        "*.3gp",
        "*.3g2",
        "*.divx",
        "*.asf",
    ]

    for pattern in patterns:
        video_filter.add_pattern(
            pattern
        )

        video_filter.add_pattern(
            pattern.upper()
        )

    return video_filter


def create_video_filter_list():

    filters = Gio.ListStore.new(
        Gtk.FileFilter
    )

    filters.append(
        create_video_filter()
    )

    return filters


# ------------------------------------------------------------
# Drag/drop file widget
# ------------------------------------------------------------

class FileDrop(Gtk.Box):

    def __init__(
            self,
            title,
            callback=None,
    ):

        super().__init__(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=8
        )

        self.title = title
        self.file = None
        self.callback = callback

        # ----------------------------------------------------
        # Label
        # ----------------------------------------------------

        self.label = Gtk.Label(
            label=f"{title}\nDrop video here"
        )

        self.label.set_margin_top(20)
        self.label.set_margin_bottom(20)

        self.append(
            self.label
        )

        # ----------------------------------------------------
        # Path entry
        # ----------------------------------------------------

        self.entry = Gtk.Entry()

        self.entry.set_hexpand(True)
        self.entry.set_editable(False)

        self.append(
            self.entry
        )

        # ----------------------------------------------------
        # Browse button
        # ----------------------------------------------------

        self.button = Gtk.Button(
            label="Browse"
        )

        self.button.connect(
            "clicked",
            self.browse
        )

        self.append(
            self.button
        )

        # ----------------------------------------------------
        # Drag/drop
        # ----------------------------------------------------

        target = Gtk.DropTarget.new(
            Gdk.FileList,
            Gdk.DragAction.COPY
        )

        target.connect(
            "drop",
            self.drop_file
        )

        self.add_controller(
            target
        )

    # --------------------------------------------------------

    @property
    def files(self):

        if self.file:
            return [self.file]

        return []

    # --------------------------------------------------------

    def set_file(self, path):

        if not path:
            self.clear()
            return

        self.file = path

        self.update_display()

    # --------------------------------------------------------

    def clear(self):

        self.file = None

        self.update_display()

    # --------------------------------------------------------

    def drop_file(
            self,
            target,
            files,
            x,
            y,
    ):

        dropped = files.get_files()

        if not dropped:
            return False

        f = dropped[0]

        path = f.get_path()

        if not path:
            return False

        self.set_file(
            path
        )

        return True

    # --------------------------------------------------------

    def update_display(self):

        if not self.file:

            self.label.set_text(
                f"{self.title}\nDrop video here"
            )

            self.entry.set_text(
                ""
            )

            if self.callback:
                self.callback()

            return

        self.label.set_text(
            f"{self.title}\nVideo loaded"
        )

        self.entry.set_text(
            self.file
        )

        if self.callback:
            self.callback()

        notify(
            status="info",
            title=self.title,
            message=os.path.basename(
                self.file
            ),
        )

    # --------------------------------------------------------

    def browse(self, button):

        dialog = Gtk.FileDialog()

        dialog.set_title(
            f"Select {self.title}"
        )

        dialog.set_filters(
            create_video_filter_list()
        )

        dialog.set_default_filter(
            create_video_filter()
        )

        dialog.open(
            self.get_root(),
            None,
            self.browse_done
        )

    # --------------------------------------------------------

    def browse_done(
            self,
            dialog,
            result,
    ):

        try:

            f = dialog.open_finish(
                result
            )

            if not f:
                return

            path = f.get_path()

            if path:
                self.set_file(
                    path
                )

        except Exception:
            pass


# ------------------------------------------------------------
# MediaInfo text widget
# ------------------------------------------------------------

class MediaInfoView(Gtk.Box):

    def __init__(
            self,
            title,
    ):

        super().__init__(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6
        )

        self.title = Gtk.Label(
            label=title
        )

        self.title.set_xalign(0)

        self.append(
            self.title
        )

        # Store this as self.scroll so it can be synchronized.
        self.scroll = Gtk.ScrolledWindow()

        self.scroll.set_hexpand(True)
        self.scroll.set_vexpand(True)

        self.text = Gtk.TextView()

        self.text.set_editable(False)
        self.text.set_cursor_visible(False)
        self.text.set_monospace(True)

        self.text.set_wrap_mode(
            Gtk.WrapMode.NONE
        )

        self.scroll.set_child(
            self.text
        )

        self.append(
            self.scroll
        )

    # --------------------------------------------------------

    def set_text(self, text):

        buffer = self.text.get_buffer()

        buffer.set_text(
            text
        )

    # --------------------------------------------------------

    def clear(self):

        self.set_text(
            ""
        )


# ------------------------------------------------------------
# Main Window
# ------------------------------------------------------------

class VideoCompare(Gtk.ApplicationWindow):

    def __init__(
            self,
            app,
    ):

        super().__init__(
            application=app
        )

        self.set_title(
            "video-compare GUI"
        )

        self.set_default_size(
            1000,
            900
        )

        # ----------------------------------------------------
        # Root
        # ----------------------------------------------------

        root = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10
        )

        root.set_margin_top(10)
        root.set_margin_bottom(10)
        root.set_margin_start(10)
        root.set_margin_end(10)

        self.set_child(
            root
        )

        # ----------------------------------------------------
        # Files
        # ----------------------------------------------------

        self.create_files(
            root
        )

        # ----------------------------------------------------
        # Notebook
        # ----------------------------------------------------

        notebook = Gtk.Notebook()

        notebook.set_vexpand(True)
        notebook.add_css_class("multitool-tabs")

        # Keep the page background identical to a normal GTK window.
        # Notebook themes may otherwise use the text-entry base color.
        provider = Gtk.CssProvider()
        provider.load_from_data(b"notebook.multitool-tabs > stack { background-color: @theme_bg_color; background-image: none; }")
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        root.append(
            notebook
        )

        self.syncing_mediainfo_scroll = False

        self.create_display(
            notebook
        )

        self.create_filters(
            notebook
        )

        self.create_color(
            notebook
        )

        self.create_mediainfo(
            notebook
        )

        # ----------------------------------------------------
        # Command preview
        # ----------------------------------------------------

        root.append(
            Gtk.Label(
                label="Command Preview"
            )
        )

        self.command = Gtk.Entry()

        self.command.set_editable(
            False
        )

        root.append(
            self.command
        )

        # ----------------------------------------------------
        # Buttons
        # ----------------------------------------------------

        buttons = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10
        )

        reset = Gtk.Button(
            label="Reset"
        )

        reset.connect(
            "clicked",
            self.reset
        )

        buttons.append(
            reset
        )

        # Load MediaInfo
        mediainfo_button = Gtk.Button(
            label="Load MediaInfo"
        )

        mediainfo_button.connect(
            "clicked",
            self.load_all_mediainfo
        )

        buttons.append(
            mediainfo_button
        )

        # Optional external GUI
        gui_button = Gtk.Button(
            label="Open MediaInfo GUI"
        )

        gui_button.connect(
            "clicked",
            self.open_mediainfo_gui
        )

        buttons.append(
            gui_button
        )

        # video-compare
        launch_button = Gtk.Button(
            label="Launch video-compare"
        )

        launch_button.connect(
            "clicked",
            self.launch
        )

        buttons.append(
            launch_button
        )

        root.append(
            buttons
        )

        self.update_command()

    # --------------------------------------------------------
    # Files
    # --------------------------------------------------------

    def create_files(
            self,
            root,
    ):

        self.left = FileDrop(
            "Left video",
            callback=self.file_changed,
        )

        self.right = FileDrop(
            "Right video",
            callback=self.file_changed,
        )

        root.append(
            self.left
        )

        root.append(
            self.right
        )

    # --------------------------------------------------------

    def file_changed(self):

        self.update_command()

        # MediaInfo is intentionally NOT automatically loaded.
        #
        # Clear the previous output so it can't accidentally
        # represent a file that is no longer selected.

        if hasattr(
                self,
                "left_info"
        ):
            self.left_info.clear()

        if hasattr(
                self,
                "right_info"
        ):
            self.right_info.clear()

    # --------------------------------------------------------
    # Display tab
    # --------------------------------------------------------

    def create_display(
            self,
            tabs,
    ):

        grid = Gtk.Grid(
            row_spacing=10,
            column_spacing=10
        )

        grid.set_margin_top(10)
        grid.set_margin_bottom(10)
        grid.set_margin_start(10)
        grid.set_margin_end(10)

        self.highdpi = Gtk.CheckButton(
            label="High DPI (-d)"
        )

        self.tenbit = Gtk.CheckButton(
            label="10-bit (-b)"
        )

        self.fit = Gtk.CheckButton(
            label="Fit display (-W)"
        )

        grid.attach(
            self.highdpi,
            0, 0, 2, 1
        )

        grid.attach(
            self.tenbit,
            0, 1, 2, 1
        )

        grid.attach(
            self.fit,
            0, 2, 2, 1
        )

        grid.attach(
            Gtk.Label(
                label="Mode"
            ),
            0, 3, 1, 1
        )

        self.mode = combo(
            [
                "Default",
                "split",
                "vstack",
                "hstack",
            ]
        )

        grid.attach(
            self.mode,
            1, 3, 1, 1
        )

        grid.attach(
            Gtk.Label(
                label="Loop"
            ),
            0, 4, 1, 1
        )

        self.loop = combo(
            [
                "Default",
                "off",
                "on",
                "pp",
            ]
        )

        grid.attach(
            self.loop,
            1, 4, 1, 1
        )

        grid.attach(
            Gtk.Label(
                label="Frame buffer"
            ),
            0, 5, 1, 1
        )

        self.buffer = Gtk.SpinButton.new_with_range(
            1,
            500,
            1
        )

        self.buffer.set_value(
            50
        )

        grid.attach(
            self.buffer,
            1, 5, 1, 1
        )

        tabs.append_page(
            grid,
            Gtk.Label(
                label="Display"
            )
        )

        self.highdpi.connect(
            "toggled",
            lambda *_: self.update_command()
        )

        self.tenbit.connect(
            "toggled",
            lambda *_: self.update_command()
        )

        self.fit.connect(
            "toggled",
            lambda *_: self.update_command()
        )

        self.mode.connect(
            "notify::selected",
            lambda *_: self.update_command()
        )

        self.loop.connect(
            "notify::selected",
            lambda *_: self.update_command()
        )

        self.buffer.connect(
            "value-changed",
            lambda *_: self.update_command()
        )

    # --------------------------------------------------------
    # Filters tab
    # --------------------------------------------------------

    def create_filters(
            self,
            tabs,
    ):

        grid = Gtk.Grid(
            row_spacing=10,
            column_spacing=10
        )

        grid.set_margin_top(10)
        grid.set_margin_bottom(10)
        grid.set_margin_start(10)
        grid.set_margin_end(10)

        self.filters = Gtk.Entry()
        self.left_filters = Gtk.Entry()
        self.right_filters = Gtk.Entry()

        rows = [
            (
                "Both (-i)",
                self.filters,
            ),
            (
                "Left (-l)",
                self.left_filters,
            ),
            (
                "Right (-r)",
                self.right_filters,
            ),
        ]

        for row, (name, widget) in enumerate(
                rows
        ):

            label = Gtk.Label(
                label=name
            )

            label.set_xalign(
                0
            )

            grid.attach(
                label,
                0, row, 1, 1
            )

            widget.set_hexpand(
                True
            )

            grid.attach(
                widget,
                1, row, 1, 1
            )

        tabs.append_page(
            grid,
            Gtk.Label(
                label="Filters"
            )
        )

        self.filters.connect(
            "changed",
            lambda *_: self.update_command()
        )

        self.left_filters.connect(
            "changed",
            lambda *_: self.update_command()
        )

        self.right_filters.connect(
            "changed",
            lambda *_: self.update_command()
        )

    # --------------------------------------------------------
    # HDR tab
    # --------------------------------------------------------

    def create_color(
            self,
            tabs,
    ):

        grid = Gtk.Grid(
            row_spacing=10,
            column_spacing=10
        )

        grid.set_margin_top(10)
        grid.set_margin_bottom(10)
        grid.set_margin_start(10)
        grid.set_margin_end(10)

        self.tone = combo(
            [
                "Default",
                "auto",
                "off",
                "on",
                "rel",
            ]
        )

        grid.attach(
            Gtk.Label(
                label="Tone map"
            ),
            0, 0, 1, 1
        )

        grid.attach(
            self.tone,
            1, 0, 1, 1
        )

        tabs.append_page(
            grid,
            Gtk.Label(
                label="HDR"
            )
        )

        self.tone.connect(
            "notify::selected",
            lambda *_: self.update_command()
        )

    # --------------------------------------------------------
    # MediaInfo tab
    # --------------------------------------------------------

    def create_mediainfo(
            self,
            tabs,
    ):

        box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10
        )

        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(10)
        box.set_margin_end(10)

        self.left_info = MediaInfoView(
            "Left video"
        )

        self.right_info = MediaInfoView(
            "Right video"
        )

        self.left_info.set_hexpand(
            True
        )

        self.right_info.set_hexpand(
            True
        )

        box.append(
            self.left_info
        )

        box.append(
            self.right_info
        )

        tabs.append_page(
            box,
            Gtk.Label(
                label="MediaInfo"
            )
        )

        # --------------------------------------------------------
        # Synchronize scrolling
        # --------------------------------------------------------

        left_adjustment = (
            self.left_info.scroll.get_vadjustment()
        )

        right_adjustment = (
            self.right_info.scroll.get_vadjustment()
        )

        left_adjustment.connect(
            "value-changed",
            self.sync_mediainfo_scroll,
            right_adjustment,
        )

        right_adjustment.connect(
            "value-changed",
            self.sync_mediainfo_scroll,
            left_adjustment,
        )

    # --------------------------------------------------------
    # Build command
    # --------------------------------------------------------

    def build_command(self):

        cmd = [
            "video-compare"
        ]

        if self.highdpi.get_active():
            cmd.append(
                "-d"
            )

        if self.tenbit.get_active():
            cmd.append(
                "-b"
            )

        if self.fit.get_active():
            cmd.append(
                "-W"
            )

        mode = selected(
            self.mode
        )

        if mode != "Default":
            cmd += [
                "-m",
                mode,
            ]

        loop = selected(
            self.loop
        )

        if loop != "Default":
            cmd += [
                "-a",
                loop,
            ]

        buffer_size = (
            self.buffer.get_value_as_int()
        )

        if buffer_size != 50:
            cmd += [
                "-f",
                str(buffer_size),
            ]

        if self.filters.get_text():
            cmd += [
                "-i",
                self.filters.get_text(),
            ]

        if self.left_filters.get_text():
            cmd += [
                "-l",
                self.left_filters.get_text(),
            ]

        if self.right_filters.get_text():
            cmd += [
                "-r",
                self.right_filters.get_text(),
            ]

        tone = selected(
            self.tone
        )

        if tone != "Default":
            cmd += [
                "-T",
                tone,
            ]

        if self.left.file:
            cmd.append(
                self.left.file
            )

        if self.right.file:
            cmd.append(
                self.right.file
            )

        return cmd

    # --------------------------------------------------------

    def update_command(self):

        if not hasattr(
                self,
                "command"
        ):
            return

        cmd = self.build_command()

        self.command.set_text(
            shlex.join(
                cmd
            )
        )

    # --------------------------------------------------------
    # Reset
    # --------------------------------------------------------

    def reset(
            self,
            button,
    ):

        self.highdpi.set_active(
            False
        )

        self.tenbit.set_active(
            False
        )

        self.fit.set_active(
            False
        )

        self.mode.set_selected(
            0
        )

        self.loop.set_selected(
            0
        )

        self.tone.set_selected(
            0
        )

        self.buffer.set_value(
            50
        )

        self.filters.set_text(
            ""
        )

        self.left_filters.set_text(
            ""
        )

        self.right_filters.set_text(
            ""
        )

        self.left.clear()
        self.right.clear()

        self.left_info.clear()
        self.right_info.clear()

        self.update_command()

    # --------------------------------------------------------
    # video-compare
    # --------------------------------------------------------

    def launch(
            self,
            button,
    ):

        if not self.left.file:

            internal_notify(
                status="warning",
                title="Missing left video",
                message="Select a left video before launching.",
            )

            return

        if not self.right.file:

            internal_notify(
                status="warning",
                title="Missing right video",
                message="Select a right video before launching.",
            )

            return

        try:

            subprocess.Popen(
                self.build_command()
            )

            internal_notify(
                status="success",
                title="video-compare",
                message="Comparison started.",
            )

        except FileNotFoundError:

            internal_notify(
                status="error",
                title="video-compare missing",
                message="video-compare could not be found.",
            )

    def sync_mediainfo_scroll(
            self,
            source,
            target,
    ):

        if self.syncing_mediainfo_scroll:
            return

        source_max = (
            source.get_upper()
            - source.get_page_size()
        )

        target_max = (
            target.get_upper()
            - target.get_page_size()
        )

        if source_max <= 0 or target_max <= 0:
            return

        # Current relative position from 0.0 -> 1.0
        position = (
            source.get_value()
            / source_max
        )

        target_value = (
            position
            * target_max
        )

        self.syncing_mediainfo_scroll = True

        try:
            target.set_value(
                target_value
            )

        finally:
            self.syncing_mediainfo_scroll = False

    # --------------------------------------------------------
    # MediaInfo CLI output
    # --------------------------------------------------------

    def get_mediainfo(
            self,
            file,
    ):

        if not file:
            return ""

        try:

            result = subprocess.run(
                [
                    "mediainfo",
                    "--Output=Text",
                    file,
                ],
                capture_output=True,
                text=True,
                check=False,
            )

        except FileNotFoundError:

            return (
                "MediaInfo is not installed."
            )

        if result.returncode != 0:

            return (
                result.stderr.strip()
                or
                f"MediaInfo exited with code "
                f"{result.returncode}."
            )

        return result.stdout

    # --------------------------------------------------------

    def load_all_mediainfo(
            self,
            button,
    ):

        if not self.left.file and not self.right.file:

            internal_notify(
                status="warning",
                title="MediaInfo",
                message="No video files selected.",
            )

            return

        if self.left.file:

            self.left_info.set_text(
                self.get_mediainfo(
                    self.left.file
                )
            )

        else:

            self.left_info.clear()

        if self.right.file:

            self.right_info.set_text(
                self.get_mediainfo(
                    self.right.file
                )
            )

        else:

            self.right_info.clear()

        internal_notify(
            status="success",
            title="MediaInfo",
            message="Media information loaded.",
        )

    # --------------------------------------------------------
    # MediaInfo external GUI
    # --------------------------------------------------------

    def open_mediainfo_gui(
            self,
            button,
    ):

        files = []

        if self.left.file:
            files.append(
                self.left.file
            )

        if self.right.file:
            files.append(
                self.right.file
            )

        if not files:

            internal_notify(
                status="warning",
                title="MediaInfo",
                message="No video files selected.",
            )

            return

        # Arch typically installs the graphical executable
        # as mediainfo-gui.

        executables = [
            "mediainfo-gui",
            "mediainfo",
        ]

        for executable in executables:

            try:

                subprocess.Popen(
                    [
                        executable,
                        *files,
                    ]
                )

                internal_notify(
                    status="success",
                    title="MediaInfo",
                    message="Opened MediaInfo GUI.",
                )

                return

            except FileNotFoundError:
                continue

        internal_notify(
            status="error",
            title="MediaInfo missing",
            message=(
                "Could not find mediainfo-gui "
                "or mediainfo."
            ),
        )


# ------------------------------------------------------------
# Application
# ------------------------------------------------------------

class App(Gtk.Application):

    def __init__(self):

        super().__init__(
            application_id=(
                "io.multinerd.linux-scripts."
                "video_compare.gui"
            )
        )

    def do_activate(self):

        win = VideoCompare(
            self
        )

        win.present()


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

if __name__ == "__main__":

    App().run()
