```mermaid
flowchart TD
  new_task[/user_message = '/new_task'/]
  new_task --> ask_for_task_name[Введите название задачи]
  
  ask_for_task_name --> read_task_name[/task_name = text/]
  read_task_name --> ask_for_task_type{Выберите тип задачи:}

  ask_for_task_type --> |reminder|read_task_type_A[/task_type = callback/]
  read_task_type_A --> ask_for_task_date[Введите дату задачи]

    ask_for_task_type --> |interval| read_task_type_B[/task_type = callback/]
    read_task_type_B --> ask_for_task_interval[Введите интервал повторения]
    ask_for_task_interval --> read_task_interval[/task_interval = text/]
    read_task_interval --> ask_for_interval_task_date[Введите дату начала задачи]
    ask_for_interval_task_date --> read_task_date
  
    ask_for_task_type --> |calendar| read_task_type_C[/task_type = callback/]
      read_task_type_C --> ask_for_task_sub_type{Введите тип календарной задачи задачи}
  
      ask_for_task_sub_type --> |dayly| read_task_sub_type_A[/task_sub_type = callback/]
      read_task_sub_type_A --> ask_for_task_time
      
      ask_for_task_sub_type --> |weekly| read_task_sub_type_B[/task_sub_type = callback/]
      read_task_sub_type_B --> ask_for_task_date_B[Введите день недели для задачи]
      ask_for_task_date_B --> read_task_date_B[/task_date = callback\ninterval = 7 days/]
      read_task_date_B --> ask_for_task_time
      
      ask_for_task_sub_type --> |mouthly| read_task_sub_type_C[/task_sub_type = callback/]
      read_task_sub_type_C --> ask_for_task_date_C[Выберите число месяца для задачи]
      ask_for_task_date_C --> read_task_date_C[/set rrule/]
      read_task_date_C --> ask_for_task_time
      
    ask_for_task_date --> read_task_date[/task_date = callback/text/]
    read_task_date --> ask_for_task_time[Введите время задачи]
    ask_for_task_time --> read_task_time[/task_time = text/]
    read_task_time --> ask_for_task_confirmation[Подтвердить задачу]
```
