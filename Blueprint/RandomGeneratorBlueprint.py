import random
def main_choice():
    while True:
        temp_choice=input("Do want to generate a random ____(Y/N):").lower()
        if temp_choice=='y':
            return True
        elif temp_choice=='n':
            return False
        else:
            print("Please enter a valid choice ie(Y/N)")
def main_choice_again():
    while True:
        temp_choice=input("Do want to generate a random ____ again(Y/N):").lower()
        if temp_choice=='y':
            return True
        elif temp_choice=='n':
            return False
        else:
            print("Please enter a valid choice ie(Y/N)")
class ____():
    content=[]
print("Welcome to random ____ generator\n")
main_choice=main_choice()
while pre_choice:
    print(random.choice(____.content)
    main_choice=main_choice_again()