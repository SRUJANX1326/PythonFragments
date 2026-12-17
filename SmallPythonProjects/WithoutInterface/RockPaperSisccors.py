import random
print("Welcome to rock paper scissors game!\n")
instance=True
while instance:
            sub_condition=input('Do you want to play rock,paper and scissors?\nY->YES\nN->NO\n').lower()
            if sub_condition not in ['y','n']:
                print('Please enter a valid choice!')
                continue
            else:
                instance=False
condition=bool(True if sub_condition.lower()=='y' else False)
while condition:
    ai=random.randint(1,3)
    if ai==1:
        ai_decision="rock"
    elif ai==2:
        ai_decision="paper"
    else:
        ai_decision="scissors"
    choice=input("Enter your choice:\nR->ROCK\nP->PAPER\nS->SCISSORS\n").lower()
    if choice not in ['r','p','s']:
        print('Please enter a valid choice!')
        continue
    if choice=='r' and ai_decision=='rock' or choice=='p' and ai_decision=='paper' or choice=='s' and ai_decision=='scissors':
        print('Its a draw!')
        print(f'MATCH:{ai_decision}vs{ai_decision}')
        instance=True
        while instance:
            sub_condition=input('Do you want to play again?\nY->YES\nN->NO\n').lower()
            if sub_condition not in ['y','n']:
                print('Please enter a valid choice!')
                continue
            else:
                instance=False
        condition=bool(True if sub_condition.lower()=='y' else False)
    elif choice=='r' and ai_decision=='paper' or choice=='p' and ai_decision=='scissors' or choice=='s' and ai_decision=='paper':
        print('You win!')
        print(f'MATCH:{"ROCK" if choice=='r' else 'PAPER' if choice=='p' else "SCISSORS"} vs {ai_decision.upper()}')
        instance=True
        while instance:
            sub_condition=input('Do you want to play again?\nY->YES\nN->NO\n').lower()
            if sub_condition not in ['y','n']:
                print('Please enter a valid choice!')
                continue
            else:
                instance=False
        condition=bool(True if sub_condition.lower()=='y' else False)
    else:
        print('Better luck next time!') 
        print(f'MATCH:{"ROCK" if choice=='r' else 'PAPER' if choice=='p' else "SCISSORS"} vs {ai_decision.upper()}')
        instance=True
        while instance:
            sub_condition=input('Do you want to play again?\nY->YES\nN->NO\n').lower()
            if sub_condition not in ['y','n']:
                print('Please enter a valid choice!')
                continue
            else:
                instance=False
        condition=bool(True if sub_condition.lower()=='y' else False)
print("\nHave a nice day,BYE💙")
