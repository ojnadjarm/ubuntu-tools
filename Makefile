.PHONY: install uninstall doctor

# Wire this checkout into the machine (idempotent).
install:
	@./install.sh

# Remove the wiring; keeps secrets/, log/, backups/ and config.env.
uninstall:
	@./uninstall.sh

# Health check for the whole pc family.
doctor:
	@bin/pc doctor
