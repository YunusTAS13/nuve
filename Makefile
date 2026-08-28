.PHONY: test examples kernel gui-kernel run-kernel run-gui run-interactive check

test:
	python3 -m unittest discover -v

examples:
	./nuve examples/merhaba.nv
	./nuve examples/fibonacci.nv
	./nuve examples/asal.nv

kernel:
	./kernel/build.sh

gui-kernel:
	./kernel/build.sh gui.nv

run-kernel: kernel
	./kernel/run.sh

run-gui:
	./kernel/run-gui.sh

run-interactive:
	./kernel/run-interactive.sh

check:
	python3 -m py_compile src/nuve.py src/bytecode.py src/c_backend.py
	python3 src/nuve --version
	./src/nuve --version
