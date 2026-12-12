garage_open = False
authorized_user = False
user_arriving = True

if user_arriving and authorized_user and not garage_open:
    print("Access granted.")
    print("Opening garage...")
    garage_open = True
else:
    print("No action taken.")

print("Garage open:", garage_open)