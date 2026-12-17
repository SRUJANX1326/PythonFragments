import random
condition=True
while condition==True:
 choice=input('Do you want roll the dice?\nChoices:\ny->YES\nn->NO\n')
 if choice.lower()=='y':
    number=int(input("Enter the number of dices you want to roll: "))
    list=[]
    for i in range(number):
        temp=random.randint(1,6)
        list.append(temp)
    print("The result of the dices are: ",list)
 elif choice.lower()=='n':
    print('Bye')
    condition=False
 else:
    print('Invalid choice')
        