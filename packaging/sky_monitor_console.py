"""Entry point of the console program, sky-monitor.exe."""

if __name__ == "__main__":
    import multiprocessing

    # First of all: the seeing log measures frames in a worker process, which is this
    # program started again with --multiprocessing-fork; the command line must not see it.
    multiprocessing.freeze_support()

    import sys

    from skymonitor.cli import main

    sys.exit(main())
