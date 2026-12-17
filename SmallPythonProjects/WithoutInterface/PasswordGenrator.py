import random
import string
def choice():
    while True:
        temp_choice=input("Do you want to genrate a password (Y/N):").lower()
        if temp_choice=='y':
            return True
        elif temp_choice=='n':
            return False
        else:
            print("Please Enter a valid choice")
def loop_choice():
    while True:
        temp_choice=input("Do you want to genrate a password again(Y/N):").lower()
        if temp_choice=='y':
            return True
        elif temp_choice=='n':
            return False
        else:
            print("Please Enter a valid choice")
def password_strenght():
    while True:
        security=input("How secure your password must be be\nL->Less secure\nH->Highly secure\nEnter your preference:").lower()
        if security=='l':
            return 'less'
        elif security=='h':
            return 'high'
        else:
            print("please enter a valid choice")
def password_generator(ps1):
    if ps1=='less':
        charecters=['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '!', '"', '#', '$', '%', '&', "'", '(', ')', '*', '+', ',', '-', '.', '/', ':', ';', '<', '=', '>', '?', '@']
        less_secure_password=''.join(random.choices(charecters,k=8))
        return less_secure_password
    else:
        charecters=['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '!', '"', '#', '$', '%', '&', "'", '(', ')', '*', '+', ',', '-', '.', '/', ':', ';', '<', '=', '>', '?', '@']
        highly_secure_password=''.join(random.choices(charecters,k=16))
        return highly_secure_password
#main code begins here
print("Welcome to password generator")
main_condition=choice()
while main_condition:
    password_strenght=password_strenght()
    password_generator=password_generator(password_strenght)
    print("The genrated password is:",str(password_generator))
    main_condition=loop_choice()
        
    