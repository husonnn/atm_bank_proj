all: atm bank

atm: atm.py helper.py
	rm -rf .pkg_atm && mkdir .pkg_atm
	cp atm.py .pkg_atm/__main__.py
	cp helper.py .pkg_atm/helper.py
	python3 -m zipapp .pkg_atm -o atm -p "/usr/bin/env python3"
	rm -rf .pkg_atm

bank: bank.py helper.py
	rm -rf .pkg_bank && mkdir .pkg_bank
	cp bank.py .pkg_bank/__main__.py
	cp helper.py .pkg_bank/helper.py
	python3 -m zipapp .pkg_bank -o bank -p "/usr/bin/env python3"
	rm -rf .pkg_bank

clean:
	rm -f atm bank bank.auth *.card
	rm -rf bankdir atmdir .pkg_atm .pkg_bank

reset:
	-pkill -f "[b]ank -s bank.auth"
	rm -rf bankdir atmdir
	rm -f bank.auth *.card