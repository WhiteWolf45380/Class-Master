import pygame
import json
import random
import os
import sys
import subprocess
import pyautogui
import pygetwindow
# pyinstaller --onefile --windowed --clean --noupx --add-data "assets;assets" --add-data "guid.pdf;." --add-data "Rapport d'utilisation.pdf;." --icon="assets/icon.ico" ClassMaster.py

def get_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


class Plan:

    def __init__(self):
        self.screen_width = 1280  # largeur initiale de l'écran
        self.screen_width = 1280  # largeur initiale de l'écran
        self.screen_height = 720  # hauteur initiale de l'écran
        self.fullscreen = False
        self.screen = pygame.Surface((1920, 1080))
        self.screen_resized = pygame.display.set_mode((self.screen_width, self.screen_height), pygame.RESIZABLE)

        pygame.init()
        pygame.display.set_caption('Générateur de plan de classe')  # titre de la page du jeu
        pygame.display.set_icon(pygame.image.load(get_path("assets/icon.ico")))  # application de l'icone
        self.running = True
        self.pressed = {}

        self.rewards = {
            "alone": 5,
            "board_distance": 3,
            "blue": 4,
            "orange": -5,
            "red": -10
        }

        self.mouse_x, self.mouse_y = pygame.mouse.get_pos()

        # plan
        self.room_row = 8
        self.room_col = [2, 3, 2]
        self.room_space = 2

        self.classroom_border = pygame.Rect(0, 0, 1920 * 0.75, 1080 * 0.95)
        self.classroom_border.center = (1920 * 0.433, 1080 * 0.5)
        self.classroom_board = pygame.Rect(0, 0, self.classroom_border.width / 2, 15)
        self.classroom_board.midtop = (self.classroom_border.midtop[0], self.classroom_border.midtop[1] + 8)
        self.classroom_sit = pygame.Rect(0, 0, 0, 0)
        self.classroom_sit_initial_x = 0
        self.classroom_sit_initial_y = 0
        self.classroom_sit_hitting = (-1, -1)

        self.room = self.create_room(self.room_col.copy(), self.room_space)
        self.room_names = [["" for _ in range(len(self.room[0]))] for _ in range(len(self.room))]
        self.room_texts = [[None for _ in range(len(self.room[0]))] for _ in range(len(self.room))]

        # chargement
        self.students_list_font = pygame.font.Font(get_path("assets/fonts/students_list_text.ttf"), 25)
        self.students_list_filename = os.path.join(os.path.dirname(sys.argv[0]), "student_list.json")
        self.students_list = {}

        self.students_list_overflow_cnt = 0
        self.students_list_overflow_cooldown = 0
        self.students_list_overflow_font = pygame.font.Font(get_path("assets/fonts/overflow.ttf"), 60)
        self.students_list_overflow_text = self.students_list_overflow_font.render("Plus d'élèves que de places assises !", 1, (250, 20, 20))
        self.students_list_overflow_text_rect = self.students_list_overflow_text.get_rect(center=(self.classroom_board.centerx, 1080 / 10))
        self.students_list_overflow_text_back = self.students_list_overflow_font.render("Plus d'élèves que de places assises !", 1, (0, 0, 0))
        self.students_list_overflow_text_back_rect = self.students_list_overflow_text_back.get_rect(center=(self.students_list_overflow_text_rect.center[0] + 3, self.students_list_overflow_text_rect.center[1] + 3))

        # barre latérale
        self.sidebar_showing = False
        self.sidebar_width_min = 75
        self.sidebar_width_max = 400
        self.sidebar_min = pygame.Surface((self.sidebar_width_min, 1080))
        self.sidebar_max = pygame.Surface((self.sidebar_width_max, 1080))
        self.sidebar_min_rect = self.sidebar_min.get_rect()
        self.sidebar_max_rect = self.sidebar_max.get_rect()
        self.sidebar_min.fill((40, 40, 40))
        self.sidebar_max.fill((40, 40, 40))
        self.sidebar_min.set_alpha(245)
        self.sidebar_max.set_alpha(245)

        self.sidebar_right_arrow = pygame.image.load(get_path("assets/right_arrow.xcf"))
        self.sidebar_right_arrow_rect = self.sidebar_right_arrow.get_rect(center=(self.sidebar_width_min * 0.5, 1080 * 0.5))
        self.sidebar_right_arrow.set_alpha(245)

            # editeur de salle
        self.room_editor_title_font = pygame.font.Font(get_path("assets/fonts/room_editor_title.ttf"), 40)
        self.room_editor_text_font = pygame.font.Font(get_path("assets/fonts/room_editor.ttf"), 30)
        self.room_editor_title_text = self.room_editor_title_font.render("Editeur de salle", 1, (255, 255, 255))
        self.room_editor_title_text_rect = self.room_editor_title_text.get_rect(center=(self.sidebar_width_max / 2, self.room_editor_title_text.get_height() * 0.7))
        self.room_editor_title_line = pygame.Rect(0, 0, self.room_editor_title_text.get_width() - 10, 2)
        self.room_editor_title_line.center = (self.sidebar_width_max / 2, self.room_editor_title_text_rect.bottom + 10)

                # nombre de rangées
        self.row_number_text = self.room_editor_text_font.render("Rangées : ", 1, (255, 255, 255))
        self.row_number_text_rect = self.row_number_text.get_rect(midleft=(20, self.room_editor_title_line.bottom + 50))
        self.row_number_value = self.room_editor_text_font.render(str(self.room_row), 1, (255, 255, 255))
        self.row_number_value_rect = self.row_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.row_number_text_rect.center[1] + 2))
        self.row_number_value_add_back = pygame.Rect(0, 0, 35, 35)
        self.row_number_value_add_back.center = (self.row_number_value_rect.center[0] + 50, self.row_number_value_rect.center[1])
        self.row_number_value_add_0 = pygame.Rect(0, 0, 20, 3)
        self.row_number_value_add_0.center = self.row_number_value_add_back.center
        self.row_number_value_add_1 = pygame.Rect(0, 0, 3, 20)
        self.row_number_value_add_1.center = self.row_number_value_add_back.center
        self.row_number_value_minus_back = pygame.Rect(0, 0, 35, 35)
        self.row_number_value_minus_back.center = (self.row_number_value_rect.center[0] - 50, self.row_number_value_rect.center[1])
        self.row_number_value_minus = pygame.Rect(0, 0, 20, 3)
        self.row_number_value_minus.center = self.row_number_value_minus_back.center

                # espace entre chaque colonne
        self.col_space_text = self.room_editor_text_font.render("Espacement : ", 1, (255, 255, 255))
        self.col_space_text_rect = self.col_space_text.get_rect(midleft=(20, self.room_editor_title_line.bottom + 100))
        self.col_space_value = self.room_editor_text_font.render(str(self.room_space), 1, (255, 255, 255))
        self.col_space_value_rect = self.col_space_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_space_text_rect.center[1] + 2))
        self.col_space_value_add_back = pygame.Rect(0, 0, 35, 35)
        self.col_space_value_add_back.center = (self.col_space_value_rect.center[0] + 50, self.col_space_value_rect.center[1])
        self.col_space_value_add_0 = pygame.Rect(0, 0, 20, 3)
        self.col_space_value_add_0.center = self.col_space_value_add_back.center
        self.col_space_value_add_1 = pygame.Rect(0, 0, 3, 20)
        self.col_space_value_add_1.center = self.col_space_value_add_back.center
        self.col_space_value_minus_back = pygame.Rect(0, 0, 35, 35)
        self.col_space_value_minus_back.center = (
        self.col_space_value_rect.center[0] - 50, self.col_space_value_rect.center[1])
        self.col_space_value_minus = pygame.Rect(0, 0, 20, 3)
        self.col_space_value_minus.center = self.col_space_value_minus_back.center

                # nombre de groupes de colonnes
        self.col_number_text = self.room_editor_text_font.render("Colonnes : ", 1, (255, 255, 255))
        self.col_number_text_rect = self.col_number_text.get_rect(midleft=(20, self.room_editor_title_line.bottom + 150))
        self.col_number_value = self.room_editor_text_font.render(str(len(self.room_col)), 1, (255, 255, 255))
        self.col_number_value_rect = self.col_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_number_text_rect.center[1] + 2))
        self.col_number_value_add_back = pygame.Rect(0, 0, 35, 35)
        self.col_number_value_add_back.center = (self.col_number_value_rect.center[0] + 50, self.col_number_value_rect.center[1])
        self.col_number_value_add_0 = pygame.Rect(0, 0, 20, 3)
        self.col_number_value_add_0.center = self.col_number_value_add_back.center
        self.col_number_value_add_1 = pygame.Rect(0, 0, 3, 20)
        self.col_number_value_add_1.center = self.col_number_value_add_back.center
        self.col_number_value_minus_back = pygame.Rect(0, 0, 35, 35)
        self.col_number_value_minus_back.center = (self.col_number_value_rect.center[0] - 50, self.col_number_value_rect.center[1])
        self.col_number_value_minus = pygame.Rect(0, 0, 20, 3)
        self.col_number_value_minus.center = self.col_number_value_minus_back.center

                # taille des colonnes
        self.col_sizes = []
        self.do_col_sizes()
        self.col_sizes_following = -1
        self.col_sizes_following_plus = True

        # boutton quitter
        self.leave_button_back = pygame.Rect(0, 0, self.sidebar_width_max, 80)
        self.leave_button_back.midbottom = (self.sidebar_width_max * 0.5, 1080)
        self.leave_button_font = pygame.font.Font(get_path("assets/fonts/leave_button.ttf"), 50)
        self.leave_button_text = self.leave_button_font.render("Quitter", 1, (255, 255, 255))
        self.leave_button_text_rect = self.leave_button_text.get_rect(center=(self.leave_button_back.center[0] + 20, self.leave_button_back.center[1]))
        self.leave_button_icon = pygame.image.load(get_path("assets/log_out.xcf"))
        self.leave_button_icon_rect = self.leave_button_icon.get_rect(midleft=(self.leave_button_back.left + 25, self.leave_button_back.center[1]))

        # boutton d'accès au manuel d'utilisation
        self.help_back = pygame.Rect(0, 0, self.sidebar_width_max, 80)
        self.help_back.midbottom = self.leave_button_back.midtop
        self.help_font = self.leave_button_font
        self.help_text = self.help_font.render("Aide", 1, (255, 255, 255))
        self.help_text_rect = self.help_text.get_rect(midleft=(self.leave_button_text_rect.left, self.help_back.centery))
        self.help_icon = pygame.image.load(get_path("assets/guide.xcf"))
        self.help_icon_rect = self.help_icon.get_rect(center=(self.leave_button_icon_rect.centerx, self.help_back.centery))

        # temps de calcul maximum
        self.testing_time_index = 1
        self.testing_time_values = [1, 5, 10, 30, 60, 300, 600, 1800, 3600]
        self.testing_time = self.testing_time_values[1]
        self.testing_time_text = self.room_editor_text_font.render("Temps de calcul (en s)", 1, (255, 255, 255))
        self.testing_time_text_rect = self.testing_time_text.get_rect(center=(self.sidebar_width_max * 0.5, self.leave_button_back.top - 200))
        self.testing_time_value = self.room_editor_text_font.render(str(self.testing_time), 1, (255, 255, 255))
        self.testing_time_value_rect = self.testing_time_value.get_rect(center=(self.testing_time_text_rect.centerx, self.testing_time_text_rect.bottom + 40))
        self.testing_time_value_add_back = pygame.Rect(0, 0, 35, 35)
        self.testing_time_value_add_back.center = (self.testing_time_value_rect.center[0] + 100, self.testing_time_value_rect.center[1])
        self.testing_time_value_add_0 = pygame.Rect(0, 0, 20, 3)
        self.testing_time_value_add_0.center = self.testing_time_value_add_back.center
        self.testing_time_value_add_1 = pygame.Rect(0, 0, 3, 20)
        self.testing_time_value_add_1.center = self.testing_time_value_add_back.center
        self.testing_time_value_minus_back = pygame.Rect(0, 0, 35, 35)
        self.testing_time_value_minus_back.center = (self.testing_time_value_rect.center[0] - 100, self.testing_time_value_rect.center[1])
        self.testing_time_value_minus = pygame.Rect(0, 0, 20, 3)
        self.testing_time_value_minus.center = self.testing_time_value_minus_back.center

        self.testing_time_line = pygame.Rect(0, 0, self.room_editor_title_text.get_width() - 10, 2)
        self.testing_time_line.center = (self.testing_time_text_rect.centerx, self.testing_time_text_rect.top - 15)
        self.testing_time_line_2 = pygame.Rect(0, 0, self.room_editor_title_text.get_width() - 10, 2)
        self.testing_time_line_2.center = (self.testing_time_text_rect.centerx, self.testing_time_text_rect.bottom + 77)

        # menu droit
        self.students_list_background_width = 1920 * 0.16
        self.students_list_background_height = 1080 * 0.80
        self.students_list_background_x = 1920 * 0.904 - self.students_list_background_width * 0.5
        self.students_list_background_y = self.classroom_border.top
        self.students_list_background = pygame.Rect(0, 0, self.students_list_background_width, self.students_list_background_height)
        self.students_list_background.topleft = (self.students_list_background_x, self.students_list_background_y)

        self.students_list_title_font = pygame.font.Font(get_path("assets/fonts/students_list_title.ttf"), 35)
        self.students_list_title_text = self.students_list_title_font.render("Liste des élèves", 1, (255, 255, 255))
        self.students_list_title_text_rect = self.students_list_title_text.get_rect(center=(self.students_list_background.center[0], self.students_list_background.top + self.students_list_title_text.get_height() * 0.75))
        self.students_list_title_line = pygame.Rect(0, 0, self.students_list_title_text.get_width() - 10, 2)
        self.students_list_title_line.center = (self.students_list_background.center[0], self.students_list_title_text_rect.bottom + 10)

            # liste des élèves
        self.students_list_limit = 12
        self.students_list_initial_y = self.students_list_background_y + self.students_list_background_height * 0.15
        self.students_list_space = abs(self.students_list_initial_y - (self.students_list_background_y + self.students_list_background_height - 100)) / self.students_list_limit
        self.students_list_following = pygame.Rect(0, 0, self.students_list_background_width - 80, 40)
        self.students_list_following_index = 0

            # bouttons de suppression et d'édition
        self.students_list_delete_0 = pygame.image.load(get_path("assets/delete_0.xcf"))
        self.students_list_delete_1 = pygame.image.load(get_path("assets/delete_1.xcf"))
        self.students_list_delete_0_rect = self.students_list_delete_0.get_rect()
        self.students_list_delete_1_rect = self.students_list_delete_1.get_rect()
        self.students_list_delete_0.set_alpha(150)

        self.students_list_edit_0 = pygame.image.load(get_path("assets/edit_0.xcf"))
        self.students_list_edit_1 = pygame.image.load(get_path("assets/edit_1.xcf"))
        self.students_list_edit_0_rect = self.students_list_edit_0.get_rect()
        self.students_list_edit_1_rect = self.students_list_edit_1.get_rect()
        self.students_list_edit_0.set_alpha(150)

            # menu d'édition
        self.edition_background = pygame.Rect(0, 0, 1920  * 1 / 2, 1080 * 3 / 4)
        self.edition_background.center = self.screen.get_rect().center
        self.edition_close_button = pygame.image.load(get_path("assets/close.xcf"))
        self.edition_close_button_rect = self.edition_close_button.get_rect(topright=(self.edition_background.topright[0] - 30, self.edition_background.topright[1] + 30))
        self.edition_close_back = pygame.Rect(0, 0, self.edition_close_button_rect.width, self.edition_close_button_rect.height)
        self.edition_close_back.center = self.edition_close_button_rect.center
        self.edition_showing = False
        self.edition_title_font = pygame.font.Font(get_path("assets/fonts/edition_title.ttf"), 55)
        self.edition_text_font = pygame.font.Font(get_path("assets/fonts/edition_text.ttf"), 40)
        self.edition_value_font = pygame.font.Font(get_path("assets/fonts/edition_text.ttf"), 27)

                # titre
        self.edition_title = self.edition_title_font.render("Menu d'édition", 1, (255, 255, 255))
        self.edition_title_rect = self.edition_title.get_rect(center=(self.edition_background.midtop[0], self.edition_background.midtop[1] + 55))

                # alone
        self.edition_alone_text = self.edition_text_font.render("Seul : ", 1, (255, 255, 255))
        self.edition_alone_text_rect = self.edition_alone_text.get_rect(center=(self.edition_background.left + 160, self.edition_background.top + 220))
        self.edition_alone_button = (self.edition_alone_text_rect.right + 50, self.edition_alone_text_rect.center[1] + 1)

                # board distance
        self.edition_board_distance_text = self.edition_text_font.render("Placement : ", 1, (255, 255, 255))
        self.edition_board_distance_text_rect = self.edition_board_distance_text.get_rect(center=(self.edition_alone_text_rect.right + 275, self.edition_alone_text_rect.center[1]))
        self.edition_board_distance_back = pygame.Rect(0, 0, 225, 50)
        self.edition_board_distance_back.center = (self.edition_board_distance_text_rect.right + 150, self.edition_board_distance_text_rect.center[1] + 1)
        self.edition_board_distance_values = {
            0: "aucun",
            1: "devant",
            2: "milieu",
            3: "derrière"
        }
        self.edition_board_distance_minus_back = pygame.Rect(0, 0, self.edition_board_distance_back.width / 4 - 2, self.edition_board_distance_back.height - 4)
        self.edition_board_distance_minus_back.midleft = (self.edition_board_distance_back.midleft[0] + 2, self.edition_board_distance_back.midleft[1])
        self.edition_board_distance_minus = pygame.Rect(0, 0, 20, 3)
        self.edition_board_distance_minus.center = self.edition_board_distance_minus_back.center
        self.edition_board_distance_plus_back = pygame.Rect(0, 0, self.edition_board_distance_back.width / 4 - 2, self.edition_board_distance_back.height - 4)
        self.edition_board_distance_plus_back.midright = (self.edition_board_distance_back.midright[0] - 2, self.edition_board_distance_back.midright[1])
        self.edition_board_distance_plus_1 = pygame.Rect(0, 0, 20, 3)
        self.edition_board_distance_plus_1.center = self.edition_board_distance_plus_back.center
        self.edition_board_distance_plus_2 = pygame.Rect(0, 0, 3, 20)
        self.edition_board_distance_plus_2.center = self.edition_board_distance_plus_back.center

                # bonds

                    # student_1
        self.edition_student_1 = ""
        self.edition_student_1_text = self.edition_text_font.render("élève 1 :", 1, (255, 255, 255))
        self.edition_student_1_text_rect = self.edition_student_1_text.get_rect(center=(self.edition_background.left + self.edition_background.width * 0.2, self.edition_background.top + self.edition_background.height * 0.55))
        self.edition_student_1_back = pygame.Rect(0, 0, 200, 50)
        self.edition_student_1_back.center = (self.edition_student_1_text_rect.center[0] - 2, self.edition_student_1_text_rect.bottom + 40)
        self.edition_student_1_value = None
        self.edition_student_1_value_rect = None

                    # student_2
        self.edition_student_2 = " . . ."
        self.edition_student_2_text = self.edition_text_font.render("élève 2 :", 1, (255, 255, 255))
        self.edition_student_2_text_rect = self.edition_student_2_text.get_rect(center=(self.edition_background.left + self.edition_background.width * 0.8, self.edition_background.top + self.edition_background.height * 0.55))
        self.edition_student_2_back = pygame.Rect(0, 0, 230, 50)
        self.edition_student_2_back.center = (self.edition_student_2_text_rect.center[0] + 13, self.edition_student_2_text_rect.bottom + 40)
        self.edition_student_2_value = self.edition_value_font.render(self.edition_student_2, 1, (255, 255, 255))
        self.edition_student_2_value_rect = self.edition_student_2_value.get_rect(midleft=(self.edition_student_2_back.left + 10, self.edition_student_2_back.center[1]))
        x = self.edition_student_2_back.right
        y = self.edition_student_2_back.centery
        self.edition_student_2_triangle = [((x - 20, y), (x - 10, y - 7), (x - 10, y + 7)), ((x - 22, y - 5), (x - 8, y - 5), (x - 15, y + 5))]
        self.edition_student_2_menu_showing = False

                        # liste déroulante
        self.edition_student_2_menu_back = pygame.Rect(0, 0, self.edition_student_2_back.width - 10, 234)
        self.edition_student_2_menu_back.midtop = self.edition_student_2_back.midbottom
        self.edition_student_2_menu_overfill = pygame.Rect(0, 0, self.edition_student_2_back.width - 10, (self.edition_background.bottom - 8  - self.edition_student_2_menu_back.bottom))
        self.edition_student_2_menu_overfill.midtop = self.edition_student_2_menu_back.midbottom
        self.edition_student_2_menu_following = ""
        self.edition_student_2_menu_students_back = pygame.Rect(0, 0, self.edition_student_2_menu_back.width - 15, self.edition_student_2_menu_back.height / 6)
        self.edition_student_2_menu_students_back.left = self.edition_student_2_menu_back.left

                            # barre de défilement de la liste déroulante
        self.edition_student_2_menu_scroll_bar_height_max = self.edition_student_2_menu_back.height
        self.edition_student_2_menu_scroll_bar_width = 15
        self.edition_student_2_menu_scroll_bar_height = self.edition_student_2_menu_scroll_bar_height_max * min(max(6 / (len(self.students_list) - (2 if self.edition_student_2 in list(self.students_list.keys()) else 1)), 0.01), 1)
        self.edition_student_2_menu_scroll_bar_back = pygame.Rect(0, 0, self.edition_student_2_menu_scroll_bar_width, self.edition_student_2_menu_scroll_bar_height_max)
        self.edition_student_2_menu_scroll_bar_back.topright = (self.edition_student_2_menu_back.topright[0], self.edition_student_2_menu_back.topright[1])
        self.edition_student_2_menu_scroll_bar = pygame.Rect(0, 0, self.edition_student_2_menu_scroll_bar_width , self.edition_student_2_menu_scroll_bar_height)
        self.edition_student_2_menu_scroll_bar.midtop = self.edition_student_2_menu_scroll_bar_back.midtop
        self.edition_student_2_menu_scroll_bar_y = self.edition_student_2_menu_scroll_bar.top
        self.edition_student_2_menu_scroll_bar_grabbing = False
        self.edition_student_2_menu_scroll_bar_delta = 0
        self.edition_student_2_menu_scroll_bar_zone = pygame.Rect(0, 0, self.edition_student_2_menu_back.width, self.edition_student_2_menu_back.height)
        self.edition_student_2_menu_scroll_bar_zone.center = self.edition_student_2_menu_back.center

                # proximité
        self.edition_proximity_text = self.edition_value_font.render("Proximité", 1, (255, 255, 255))
        self.edition_proximity_text_rect = self.edition_proximity_text.get_rect(center=(self.edition_background.centerx, self.edition_background.centery - 50))
        self.edition_proximity_values = {
            "blue": (self.edition_background.centerx, self.edition_student_1_back.centery - 96, (0, 200, 255)),
            "green": (self.edition_background.centerx, self.edition_student_1_back.centery - 32, (40, 240, 0)),
            "orange": (self.edition_background.centerx, self.edition_student_1_back.centery + 32, (255, 125, 0)),
            "red": (self.edition_background.centerx, self.edition_student_1_back.centery + 96, (255, 0, 0)),
        }

                # placement manuel
        self.edition_manual_placement_font = pygame.font.Font(get_path("assets/fonts/edition_text.ttf"), 30)
        self.edition_manual_placement_text = self.edition_text_font.render("Placer Manuellement", 1, (0, 0, 0))
        self.edition_manual_placement_text_rect = self.edition_manual_placement_text.get_rect(center=(self.edition_background.centerx, self.edition_background.bottom - 90))
        self.edition_manual_placement_back = pygame.Rect(0, 0, self.edition_manual_placement_text.get_width() + 40, self.edition_manual_placement_text.get_height() + 20)
        self.edition_manual_placement_back.center = self.edition_manual_placement_text_rect.center
        self.edition_manual_placement_placing = False
        self.edition_manual_placement_notif_font = self.students_list_overflow_font
        self.edition_manual_placement_notif_text = self.edition_manual_placement_notif_font.render("Cliquer sur une place pour l'élève", 1, (255, 0, 0))
        self.edition_manual_placement_notif_text_rect = self.edition_manual_placement_notif_text.get_rect(center=(self.classroom_board.centerx, 108))

            # barre de défilement
        self.scroll_bar_height_max = self.students_list_space * self.students_list_limit - 15
        self.scroll_bar_width = 15
        self.scroll_bar_height = self.scroll_bar_height_max * len(self.students_list) / self.students_list_limit
        self.scroll_bar_back = pygame.Rect(0, 0, self.scroll_bar_width, self.scroll_bar_height_max)
        self.scroll_bar_back.topright = (self.students_list_background.right - 30, self.students_list_initial_y - 20)
        self.scroll_bar = pygame.Rect(0, 0, self.scroll_bar_width, self.scroll_bar_height)
        self.scroll_bar.midtop = self.scroll_bar_back.midtop
        self.scroll_bar_y = self.scroll_bar.top
        self.scroll_bar_grabbing = False
        self.scroll_bar_delta = 0
        self.scroll_bar_zone = pygame.Rect(0, 0, self.students_list_background.width - 40, self.students_list_background.height * 3 / 4)
        self.scroll_bar_zone.center = self.students_list_background.center

            # boutton d'ajout
        self.add_button = pygame.image.load(get_path("assets/add.xcf"))
        self.add_button_rect = self.add_button.get_rect(center=(self.students_list_background.left + self.students_list_background.width / 5, self.students_list_background.bottom - 58))
        self.add_input_box = pygame.Rect(0, 0, 200, 40)
        self.add_input_box.center = (self.add_button_rect.center[0], self.add_button_rect.top - 20)
        self.add_input_box_show = False
        self.add_input_box_active = False
        self.add_input_box_content = ""
        self.add_input_box_cooldown = 0
        self.add_input_box_cursor = False
        self.add_input_box_limit = 0
        self.add_input_box_font = pygame.font.Font(get_path("assets/fonts/input_box.ttf"), 25)
        self.add_input_box_text = self.add_input_box_font.render(self.add_input_box_content, 1, (0, 0, 0))
        self.add_input_box_text_rect = self.add_input_box_text.get_rect(midleft=(self.add_input_box.left + 10, self.add_input_box.midleft[1]))
        self.add_button_back = pygame.Rect(0, 0, self.add_button.get_width(), self.add_button.get_height())
        self.add_button_back.center = self.add_button_rect.center

            # boutton d'import
        self.import_button = pygame.image.load(get_path("assets/import.xcf"))
        self.import_button_rect = self.import_button.get_rect(center=(self.students_list_background_x + 0.5 * self.students_list_background_width, self.add_button_rect.center[1]))
        self.import_button_back = pygame.Rect(0, 0, self.import_button.get_width(), self.import_button.get_height())
        self.import_button_back.center = self.import_button_rect.center

            # boutton d'export
        self.export_button = pygame.image.load(get_path("assets/export.xcf"))
        self.export_button_rect = self.export_button.get_rect(center=(self.students_list_background_x + 4 / 5 * self.students_list_background_width, self.add_button_rect.center[1]))
        self.export_button_back = pygame.Rect(0, 0, self.export_button.get_width(), self.export_button.get_height())
        self.export_button_back.center = self.export_button_rect.center

        # ligne de séparation
        self.separation_line = pygame.Rect(0, 0, self.students_list_title_text.get_width() - 10, 2)
        self.separation_line.center = (self.students_list_background.center[0], self.scroll_bar_back.bottom + (self.add_button_back.top - self.scroll_bar_back.bottom) / 2)

        # boutton de génération
        self.generate_button_back = pygame.Rect(0, 0, self.students_list_background_width - 2, 75)
        self.generate_button_back.midtop = (self.students_list_background_x + self.students_list_background_width / 2, self.students_list_background_y + self.students_list_background_height + 25)
        self.generate_button_font = pygame.font.Font(get_path("assets/fonts/generate_button.ttf"), 50)
        self.generate_button_text = self.generate_button_font.render("Générer", 1, (255, 255, 255))
        self.generate_button_text_rect = self.generate_button_text.get_rect(center=(self.generate_button_back.center[0] + self.students_list_background_width * 0.015, self.generate_button_back.center[1]))

        # écran de génération
        self.generating_background = pygame.Surface((1920, 1080))
        self.generating_background.set_alpha(235)
        self.generating_title_font = pygame.font.Font(get_path("assets/fonts/generating.ttf"), 70)
        self.generating_text_font = pygame.font.Font(get_path("assets/fonts/generating.ttf"), 35)
        self.generating_title = self.generating_title_font.render("Génération en cours...", 1, (255, 0, 0))
        self.generating_title_rect = self.generating_title.get_rect(center=(1920 / 2, 1080 / 2))
        self.generating_text = self.generating_text_font.render(f"(temps de calcul maximum: {self.testing_time}s)", 1, (255, 0, 0))
        self.generating_text_rect = self.generating_text.get_rect(center=(1920 / 2, 1080 / 2 + 50))

        # taux de correspondance
        self.matching_rate = 0
        self.matching_rate_colors = {}
        for rate in range(101):
            self.matching_rate_colors[rate] = (60, 175, 255) if rate == 100 else (80, 240, 64) if rate >= 80 else (240, 255, 0) if rate >= 50 else (255, 200, 0) if rate >= 30 else (255, 0, 0)
        self.matching_rate_font = pygame.font.Font(get_path("assets/fonts/matching_rate.ttf"), 20)
        self.matching_rate_text = self.matching_rate_font.render(f"Correspondance :", 1, (255, 255, 255))
        self.matching_rate_text_rect = self.matching_rate_text.get_rect(midleft=(self.generate_button_back.left + 20, self.generate_button_back.bottom + 30))
        self.matching_rate_value = self.matching_rate_font.render(f"{int(self.matching_rate)}%", 1, self.matching_rate_colors[self.matching_rate])
        self.matching_rate_value_rect = self.matching_rate_value.get_rect(midleft=(self.matching_rate_text_rect.right + 10, self.matching_rate_text_rect.centery))

        # erreur de chargement
        self.load_error_font = self.students_list_overflow_font
        self.load_error_text = self.load_error_font.render("Auncun fichier sauvegardé", 1, (255, 0, 0))
        self.load_error_text_rect = self.load_error_text.get_rect(center=(self.classroom_board.centerx, 108))
        self.load_error_showing = False
        self.load_error_timer = 0
        self.load_error_alpha = 0
        self.load_error_down = False

        # notification de sauvegarde
        self.save_font = self.load_error_font
        self.save_text = self.save_font.render("Liste des élèves sauvegardée", 1, (255, 0, 0))
        self.save_text_rect = self.save_text.get_rect(center=self.load_error_text_rect.center)
        self.save_showing = False
        self.save_timer = 0
        self.save_alpha = 0
        self.save_down = False

        # notification d'erreur de permission
        self.permission_error_font = self.students_list_overflow_font
        self.permission_error_text = self.permission_error_font.render("Erreur de permission", 1, (255, 0, 0))
        self.permission_error_text_rect = self.permission_error_text.get_rect(center=(self.classroom_board.centerx, 108))
        self.permission_error_showing = False
        self.permission_error_timer = 0
        self.permission_error_alpha = 0
        self.permission_error_down = False

        # screen du plan de class
        self.screen_image = pygame.image.load(get_path("assets/screen.xcf"))
        self.screen_image_rect = self.screen_image.get_rect(center=(self.classroom_border.right - 80, self.classroom_border.top + 60))
        self.screen_back = pygame.Rect(0, 0, self.screen_image.get_width(), self.screen_image.get_height())
        self.screen_back.center = self.screen_image_rect.center
        self.screen_path = os.path.join(os.path.dirname(sys.argv[0]), "plan de classe.png")

        # rapport d'utilisation
        self.report_image = pygame.image.load(get_path("assets/report_flag.xcf"))
        self.report_image_rect = self.report_image.get_rect(center=(self.classroom_border.left + 80, self.classroom_border.top + 60))
        self.report_back = pygame.Rect(0, 0, self.report_image.get_width(), self.report_image.get_height())
        self.report_back.center = self.report_image_rect.center

    def start(self):
        while self.running:
            x, y = pygame.mouse.get_pos()
            self.mouse_x = x / (self.screen_resized.get_width() / 1920)
            self.mouse_y = y / (self.screen_resized.get_height() / 1080)

            self.loop()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # si un bouton de la souris est pressé
                    event.pos = (event.pos[0] / (self.screen_resized.get_width() / 1920),
                                 event.pos[1] / (self.screen_resized.get_height() / 1080))
                    self.add_input_box_cursor = False
                    self.add_input_box_active = False

                    if not self.edition_showing:
                        if self.scroll_bar.collidepoint(event.pos):  # barre de défilement
                            self.scroll_bar_delta = self.scroll_bar_y - self.mouse_y
                            self.scroll_bar_grabbing = True

                        elif self.students_list_delete_0_rect.collidepoint(event.pos) and len(self.students_list.keys()) > 0:
                            deleting = list(self.students_list.keys())[self.students_list_following_index]
                            self.students_list.pop(deleting)
                            new_height = self.scroll_bar_height_max * 1 / max(len(self.students_list) / self.students_list_limit, 1)
                            self.scroll_bar_y = min(max(self.scroll_bar_y - (new_height - self.scroll_bar_height) / 2, self.scroll_bar_back.top), self.scroll_bar_back.bottom + (1 if new_height != self.scroll_bar_height_max else 0) - new_height)
                            self.scroll_bar_height = new_height

                        elif self.students_list_edit_0_rect.collidepoint(event.pos) and len(self.students_list.keys()) > 0:
                            self.edition_showing = True
                            self.edition_student_1 = list(self.students_list.keys())[self.students_list_following_index]
                            self.edition_student_1_value, self.edition_student_1_value_rect = self.truncation(self.edition_student_1, (255, 255, 255), self.edition_value_font, self.edition_student_1_back.width - 20)
                            self.edition_student_1_value_rect = self.edition_student_1_value.get_rect(midleft=(self.edition_student_1_back.left + 10, self.edition_student_1_back.center[1]))
                            self.edition_student_2_menu_scroll_bar_height = self.edition_student_2_menu_scroll_bar_height_max * min(max(6 / max(1, (len(self.students_list) - (2 if self.edition_student_2 in list(self.students_list.keys()) else 1))), 0.01), 1)
                            self.edition_student_2_menu_scroll_bar = pygame.Rect(0, 0, self.edition_student_2_menu_scroll_bar_width, self.edition_student_2_menu_scroll_bar_height)

                        elif self.leave_button_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.running = False

                        elif self.help_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.sidebar_showing = False
                            subprocess.Popen(["start", "", get_path("guid.pdf")], shell=True)

                        elif self.add_button_rect.collidepoint(event.pos):
                            self.add_input_box_show = not self.add_input_box_show
                            self.add_input_box_content = ""
                            if self.add_input_box_show:
                                self.add_input_box_active = True

                        elif self.add_input_box.collidepoint(event.pos):
                            self.add_input_box_active = not self.add_input_box_active

                        elif self.import_button_rect.collidepoint(event.pos):
                            self.load()

                        elif self.export_button_rect.collidepoint(event.pos):
                            self.save()

                        elif self.generate_button_back.collidepoint(event.pos):
                            self.generate()

                        elif self.classroom_sit_hitting != (-1, -1) and not self.sidebar_showing:
                            if not self.edition_manual_placement_placing:
                                self.room[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]] *= -1
                            elif self.room[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]] != -1:
                                for row in range(len(self.room_names)):
                                    if self.edition_student_1 in self.room_names[row]:
                                        for col in range(len(self.room_names[row])):
                                            if self.room_names[row][col] == self.edition_student_1:
                                                self.room_names[row][col] = self.room_names[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]]
                                                self.room_texts[row][col] = self.student_sit(self.room_names[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]])

                                self.room_names[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]] = self.edition_student_1
                                self.room_texts[self.classroom_sit_hitting[0]][self.classroom_sit_hitting[1]] = self.student_sit(self.edition_student_1)
                                self.edition_manual_placement_placing = False

                                max_value = self.calc_max_value(self.students_list)
                                if max_value > 0:
                                    self.matching_rate = round(100 * self.evaluate(self.room_names) / max_value)
                                else:
                                    self.matching_rate = 100
                                self.matching_rate_value = self.matching_rate_font.render(f"{int(self.matching_rate)}%", 1, self.matching_rate_colors[self.matching_rate])
                                self.matching_rate_value_rect = self.matching_rate_value.get_rect(midleft=(
                                self.matching_rate_text_rect.right + 10, self.matching_rate_text_rect.centery))

                        elif self.row_number_value_minus_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.room_row = max(1, self.room_row - 1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.row_number_value = self.room_editor_text_font.render(str(self.room_row), 1, (255, 255, 255))
                            self.row_number_value_rect = self.row_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.row_number_text_rect.center[1] + 2))

                        elif self.row_number_value_add_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.room_row = min(15, self.room_row + 1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.row_number_value = self.room_editor_text_font.render(str(self.room_row), 1, (255, 255, 255))
                            self.row_number_value_rect = self.row_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.row_number_text_rect.center[1] + 2))

                        elif self.col_space_value_minus_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.room_space = max(1, self.room_space - 1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.col_space_value = self.room_editor_text_font.render(str(self.room_space), 1,(255, 255, 255))
                            self.col_space_value_rect = self.col_space_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_space_text_rect.center[1] + 2))

                        elif self.col_space_value_add_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.room_space = min(10, self.room_space + 1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.col_space_value = self.room_editor_text_font.render(str(self.room_space), 1,(255, 255, 255))
                            self.col_space_value_rect = self.col_space_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_space_text_rect.center[1] + 2))

                        elif self.col_number_value_minus_back.collidepoint(event.pos) and len(self.room_col) > 1 and self.sidebar_showing:
                            self.room_col.pop(-1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.col_number_value = self.room_editor_text_font.render(str(len(self.room_col)), 1,(255, 255, 255))
                            self.col_number_value_rect = self.col_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_number_text_rect.center[1] + 2))
                            self.do_col_sizes()

                        elif self.col_number_value_add_back.collidepoint(event.pos) and len(self.room_col) < 10 and self.sidebar_showing:
                            self.room_col.append(1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.col_number_value = self.room_editor_text_font.render(str(len(self.room_col)), 1,(255, 255, 255))
                            self.col_number_value_rect = self.col_number_value.get_rect(center=(self.sidebar_width_max * 0.7, self.col_number_text_rect.center[1] + 2))
                            self.do_col_sizes()

                        elif self.col_sizes_following != -1 and self.sidebar_showing:
                            if self.col_sizes_following_plus:
                                self.room_col[self.col_sizes_following] = min(30, self.room_col[self.col_sizes_following] + 1)
                            else:
                                self.room_col[self.col_sizes_following] = max(1, self.room_col[self.col_sizes_following] - 1)
                            self.room = self.create_room(self.room_col.copy(), self.room_space)
                            self.col_sizes[self.col_sizes_following][2] = self.room_editor_text_font.render(str(self.room_col[self.col_sizes_following]), 1, (255, 255, 255))
                            self.col_sizes[self.col_sizes_following][3].center = (self.sidebar_width_max * 0.7, self.col_sizes[self.col_sizes_following][1].center[1] + 2)

                        elif self.testing_time_value_minus_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.testing_time_index = max(0, self.testing_time_index - 1)
                            self.testing_time = self.testing_time_values[self.testing_time_index]
                            self.testing_time_value = self.room_editor_text_font.render(str(self.testing_time), 1, (255, 255, 255))
                            self.testing_time_value_rect = self.testing_time_value.get_rect(center=self.testing_time_value_rect.center)
                            self.generating_text = self.generating_text_font.render(f"(temps de calcul maximum: {self.testing_time}s)", 1, (255, 0, 0))
                            self.generating_text_rect = self.generating_text.get_rect(center=(1920 / 2, 1080 / 2 + 50))

                        elif self.testing_time_value_add_back.collidepoint(event.pos) and self.sidebar_showing:
                            self.testing_time_index = min(len(self.testing_time_values) - 1, self.testing_time_index + 1)
                            self.testing_time = self.testing_time_values[self.testing_time_index]
                            self.testing_time_value = self.room_editor_text_font.render(str(self.testing_time), 1, (255, 255, 255))
                            self.testing_time_value_rect = self.testing_time_value.get_rect(center=self.testing_time_value_rect.center)
                            self.generating_text = self.generating_text_font.render(f"(temps de calcul maximum: {self.testing_time}s)", 1, (255, 0, 0))
                            self.generating_text_rect = self.generating_text.get_rect(center=(1920 / 2, 1080 / 2 + 50))

                        elif self.report_back.collidepoint(event.pos) and not self.sidebar_showing:
                            subprocess.Popen(["start", "", get_path("Rapport d'utilisation.pdf")], shell=True)

                        elif self.screen_back.collidepoint(event.pos):
                            windows = pygetwindow.getWindowsWithTitle("Générateur de plan de classe")
                            if windows:
                                win = windows[0]
                                x = win.left
                                y = win.top
                            else:
                                x = 0
                                y = 0

                            correct_x = x + self.classroom_border.left * self.screen_resized.get_width() // 1920 + (9 if not self.fullscreen else 0)
                            correct_y = y + self.classroom_border.top * self.screen_resized.get_height() // 1080 + (31 if not self.fullscreen else 0)
                            correct_width = self.classroom_border.width * self.screen_resized.get_width() // 1920
                            correct_height = self.classroom_border.height * self.screen_resized.get_height() // 1080

                            screenshot = pyautogui.screenshot(region=(correct_x, correct_y, correct_width, correct_height))
                            try:
                                screenshot.save(self.screen_path)
                                os.startfile(self.screen_path)
                            except PermissionError as e:
                                print("Erreur de permission", e)
                                self.permission_error_showing = True
                                self.permission_error_timer = pygame.time.get_ticks()
                                self.permission_error_down = False

                    else:
                        if self.edition_close_back.collidepoint(event.pos):
                            self.edition_showing = False
                            self.edition_student_2_menu_showing = False
                            self.edition_student_1 = ""
                            self.edition_student_2 = " . . ."
                            self.edition_student_2_value = self.edition_value_font.render(self.edition_student_2, 1,(255, 255, 255))
                            self.edition_student_2_value_rect = self.edition_student_2_value.get_rect(midleft=(self.edition_student_2_back.left + 10, self.edition_student_2_back.center[1]))

                        elif ((self.edition_alone_button[0] - event.pos[0])**2 + (self.edition_alone_button[1] - event.pos[1])**2)**0.5 <= 18:
                            self.students_list[self.edition_student_1]["alone"] = not self.students_list[self.edition_student_1]["alone"]

                        elif self.edition_board_distance_minus_back.collidepoint(event.pos):
                            self.students_list[self.edition_student_1]["board_distance"] = max(0, self.students_list[self.edition_student_1]["board_distance"] - 1)

                        elif self.edition_board_distance_plus_back.collidepoint(event.pos):
                            self.students_list[self.edition_student_1]["board_distance"] = min(3, self.students_list[self.edition_student_1]["board_distance"] + 1)

                        elif self.edition_student_2_back.collidepoint(event.pos):
                            self.edition_student_2_menu_showing = not self.edition_student_2_menu_showing

                        elif self.edition_student_2_menu_scroll_bar.collidepoint(event.pos):
                            self.edition_student_2_menu_scroll_bar_delta = self.edition_student_2_menu_scroll_bar_y - self.mouse_y
                            self.edition_student_2_menu_scroll_bar_grabbing = True

                        elif self.edition_student_2_menu_following != "":
                            self.edition_student_2 = self.edition_student_2_menu_following
                            self.edition_student_2_menu_showing = False
                            self.edition_student_2_value, self.edition_student_2_value_rect = self.truncation(self.edition_student_2, (255, 255, 255), self.edition_value_font, self.edition_student_2_back.width - 20)
                            self.edition_student_2_value_rect = self.edition_student_2_value.get_rect(midleft=(self.edition_student_2_back.left + 10, self.edition_student_2_back.center[1]))
                            self.edition_student_2_menu_scroll_bar_height = self.edition_student_2_menu_scroll_bar_height_max * min(max(6 / max(len(self.students_list) - (2 if self.edition_student_2 in list(self.students_list.keys()) else 1), 1), 0.01), 1)
                            self.edition_student_2_menu_scroll_bar = pygame.Rect(0, 0, self.edition_student_2_menu_scroll_bar_width, self.edition_student_2_menu_scroll_bar_height)
                            self.edition_student_2_menu_scroll_bar.midtop = self.edition_student_2_menu_scroll_bar_back.midtop
                            self.edition_student_2_menu_scroll_bar_y = self.edition_student_2_menu_scroll_bar.top

                        elif ((self.edition_proximity_values["blue"][0] - event.pos[0])**2 + (self.edition_proximity_values["blue"][1] - event.pos[1])**2)**0.5 <= 18 and self.edition_student_2 != " . . .":
                            self.changin_bond("blue")

                        elif ((self.edition_proximity_values["green"][0] - event.pos[0])**2 + (self.edition_proximity_values["green"][1] - event.pos[1])**2)**0.5 <= 18 and self.edition_student_2 != " . . .":
                            self.students_list[self.edition_student_1]["bonds"].pop(self.edition_student_2, None)
                            self.students_list[self.edition_student_2]["bonds"].pop(self.edition_student_1, None)

                        elif ((self.edition_proximity_values["orange"][0] - event.pos[0])**2 + (self.edition_proximity_values["orange"][1] - event.pos[1])**2)**0.5 <= 18 and self.edition_student_2 != " . . .":
                            self.changin_bond("orange")

                        elif ((self.edition_proximity_values["red"][0] - event.pos[0])**2 + (self.edition_proximity_values["red"][1] - event.pos[1])**2)**0.5 <= 18 and self.edition_student_2 != " . . .":
                            self.changin_bond("red")

                        elif self.edition_manual_placement_back.collidepoint(event.pos) and (not self.edition_student_2_menu_back.collidepoint(event.pos) if self.edition_student_2_menu_showing else True):
                            self.edition_showing = False
                            self.edition_manual_placement_placing = not self.edition_manual_placement_placing

                elif event.type == pygame.MOUSEBUTTONUP:
                    self.scroll_bar_grabbing = False
                    self.edition_student_2_menu_scroll_bar_grabbing = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F11:
                        if self.fullscreen:
                            self.screen_resized = pygame.display.set_mode((self.screen_width, self.screen_height), pygame.RESIZABLE)
                        else:
                            self.screen_resized = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        self.fullscreen = not self.fullscreen

                    elif self.add_input_box_active:
                        if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
                            ok = False
                            cnt = 1
                            if self.add_input_box_content != "":
                                name = self.add_input_box_content
                                while not ok:
                                    cnt += 1
                                    if name in self.students_list.keys():
                                        name = self.add_input_box_content + f" {cnt}"
                                    else:
                                        self.students_list[name] = {
                                            "card": None,
                                            "board_distance": 0,
                                            "bonds": {},
                                            "alone": False,
                                        }
                                        self.students_list[name]["card"] = self.new_student(name)
                                        ok = True
                            self.add_input_box_content = ""  # réinitialisation du texte après validation
                            self.add_input_box_active = False
                            self.add_input_box_show = False

                        elif event.key == pygame.K_BACKSPACE:
                            self.add_input_box_cooldown = pygame.time.get_ticks()
                            self.add_input_box_cursor = True
                            self.add_input_box_content = self.add_input_box_content[:-1]  # supprime le dernier caractère
                            while self.add_input_box_text.get_width() <= 165 and self.add_input_box_limit > 0:
                                self.add_input_box_limit = max(0, self.add_input_box_limit - 1)

                                self.add_input_box_text = self.add_input_box_font.render(self.add_input_box_content[self.add_input_box_limit:], 1, (0, 0, 0))
                        else:
                            self.add_input_box_cooldown = pygame.time.get_ticks()
                            self.add_input_box_cursor = True
                            self.add_input_box_content += event.unicode  # ajoute le caractère tapé
                            self.add_input_box_text = self.add_input_box_font.render(self.add_input_box_content[self.add_input_box_limit:], 1, (0, 0, 0))
                            while self.add_input_box_text.get_width() > 175:
                                self.add_input_box_limit += 1
                                self.add_input_box_limit += 1
                                self.add_input_box_text = self.add_input_box_font.render(self.add_input_box_content[self.add_input_box_limit:], 1, (0, 0, 0))

                    self.pressed[event.key] = True

                elif event.type == pygame.MOUSEWHEEL:
                    if self.scroll_bar_zone.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                        self.scroll_bar_y = min(max(self.scroll_bar_y - event.y * 21, self.scroll_bar_back.top), self.scroll_bar_back.bottom + (1 if self.scroll_bar_height != self.scroll_bar_height_max else 0) - self.scroll_bar_height)

                    elif self.edition_student_2_menu_scroll_bar_zone.collidepoint((self.mouse_x, self.mouse_y)) and self.edition_student_2_menu_showing:
                        self.edition_student_2_menu_scroll_bar_y = min(max(self.edition_student_2_menu_scroll_bar_y - event.y * 8, self.edition_student_2_menu_scroll_bar_back.top), self.edition_student_2_menu_scroll_bar_back.bottom - self.edition_student_2_menu_scroll_bar_height)

                elif event.type == pygame.KEYUP:
                    self.pressed[event.key] = False

            self.screen_resized.blit(pygame.transform.scale(self.screen, (self.screen_resized.get_width(), self.screen_resized.get_height())), (0, 0))
            pygame.display.update()

    def loop(self):
        self.screen.fill((101, 67, 33))

        # la classe
        pygame.draw.rect(self.screen, (205, 170, 125), self.classroom_border, border_radius=7)
        pygame.draw.rect(self.screen, (0, 0, 0), self.classroom_border, 8, border_radius=7)
        pygame.draw.rect(self.screen, (80, 80, 230), self.classroom_board)

        self.classroom_sit_hitting = (-1, -1)
        for row in range(self.room_row):
            for col in range(len(self.room[0])):
                if self.room[row][col] == 1 or self.room[row][col] == -1:
                    self.classroom_sit.midleft = (self.classroom_sit_initial_x + col * self.classroom_sit.width, self.classroom_sit_initial_y + 2 * row * self.classroom_sit.height)
                    pygame.draw.rect(self.screen, (50, 50, 50) if self.room[row][col] == -1 else (200, 200, 200) if self.classroom_sit.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing and not self.sidebar_showing else (255, 255, 255), self.classroom_sit)
                    pygame.draw.rect(self.screen, (0, 0, 0), self.classroom_sit, 3)
                    if self.room_texts[row][col] is not None:
                        self.room_texts[row][col][1].center = self.classroom_sit.center
                        self.screen.blit(self.room_texts[row][col][0], self.room_texts[row][col][1])
                    if self.classroom_sit.collidepoint((self.mouse_x, self.mouse_y)):
                        self.classroom_sit_hitting = (row, col)

        # rapport d'utilisation
        if self.report_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.sidebar_showing:
            pygame.draw.rect(self.screen, (60, 60, 60), self.report_back, border_radius=10)
        else:
            pygame.draw.rect(self.screen, (80, 80, 80), self.report_back, border_radius=10)
        pygame.draw.rect(self.screen, (0, 0, 0), self.report_back, 2, border_radius=10)
        self.screen.blit(self.report_image, self.report_image_rect)

        # screen du plan de class
        if self.screen_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.sidebar_showing:
            pygame.draw.rect(self.screen, (60, 60, 60), self.screen_back, border_radius=10)
        else:
            pygame.draw.rect(self.screen, (80, 80, 80), self.screen_back, border_radius=10)
        pygame.draw.rect(self.screen, (0, 0, 0), self.screen_back, 2, border_radius=10)
        self.screen.blit(self.screen_image, self.screen_image_rect)

        # volet latéral à gauche
        if self.mouse_x <= self.sidebar_min.get_width() or self.sidebar_showing and self.mouse_x <= self.sidebar_max.get_width():
            self.sidebar_showing = True

        elif self.mouse_x > self.sidebar_max.get_width():
            self.sidebar_showing = False

        self.screen.blit(self.sidebar_max, self.sidebar_min_rect) if self.sidebar_showing else self.screen.blit(self.sidebar_min, self.sidebar_max_rect)
        if not self.sidebar_showing:
            self.screen.blit(self.sidebar_right_arrow, self.sidebar_right_arrow_rect)
        else:
            # éditeur de salle
            self.screen.blit(self.room_editor_title_text, self.room_editor_title_text_rect)
            pygame.draw.rect(self.screen, (255, 255, 255), self.room_editor_title_line, border_radius=30)

                # nombre de rangées
            self.screen.blit(self.row_number_text, self.row_number_text_rect)
            self.screen.blit(self.row_number_value, self.row_number_value_rect)
            if self.row_number_value_add_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.row_number_value_add_back, border_radius=8)
            elif self.row_number_value_minus_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.row_number_value_minus_back, border_radius=8)
            pygame.draw.rect(self.screen, (255, 255, 255), self.row_number_value_add_0, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.row_number_value_add_1, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.row_number_value_minus, border_radius=3)

                # espace entre les colonnes
            self.screen.blit(self.col_space_text, self.col_space_text_rect)
            self.screen.blit(self.col_space_value, self.col_space_value_rect)
            if self.col_space_value_add_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.col_space_value_add_back, border_radius=8)
            elif self.col_space_value_minus_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.col_space_value_minus_back, border_radius=8)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_space_value_add_0, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_space_value_add_1, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_space_value_minus, border_radius=3)

                # le nombre de colonnes
            self.screen.blit(self.col_number_text, self.col_number_text_rect)
            self.screen.blit(self.col_number_value, self.col_number_value_rect)
            if self.col_number_value_add_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.col_number_value_add_back, border_radius=8)
            elif self.col_number_value_minus_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                pygame.draw.rect(self.screen, (80, 80, 80), self.col_number_value_minus_back, border_radius=8)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_number_value_add_0, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_number_value_add_1, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.col_number_value_minus, border_radius=3)

                # la taille des colonnes
            self.col_sizes_following = -1
            for i, element in enumerate(self.col_sizes):
                self.screen.blit(element[0], element[1])
                self.screen.blit(element[2], element[3])
                if element[4].collidepoint((self.mouse_x, self.mouse_y)):
                    pygame.draw.rect(self.screen, (80, 80, 80), element[4], border_radius=8)
                    self.col_sizes_following_plus = True
                    self.col_sizes_following = i
                elif element[7].collidepoint((self.mouse_x, self.mouse_y)):
                    pygame.draw.rect(self.screen, (80, 80, 80), element[7], border_radius=8)
                    self.col_sizes_following_plus = False
                    self.col_sizes_following = i

                pygame.draw.rect(self.screen, (255, 255, 255), element[5], border_radius=3)
                pygame.draw.rect(self.screen, (255, 255, 255), element[6], border_radius=3)
                pygame.draw.rect(self.screen, (255, 255, 255), element[8], border_radius=3)

            # temps de calcul maximum
            pygame.draw.rect(self.screen, (255, 255, 255), self.testing_time_line)
            pygame.draw.rect(self.screen, (255, 255, 255), self.testing_time_line_2)
            self.screen.blit(self.testing_time_text, self.testing_time_text_rect)
            self.screen.blit(self.testing_time_value, self.testing_time_value_rect)
            if self.testing_time_value_add_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (80, 80, 80), self.testing_time_value_add_back, border_radius=8)
            elif self.testing_time_value_minus_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (80, 80, 80), self.testing_time_value_minus_back, border_radius=8)
            pygame.draw.rect(self.screen, (255, 255, 255), self.testing_time_value_add_0, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.testing_time_value_add_1, border_radius=3)
            pygame.draw.rect(self.screen, (255, 255, 255), self.testing_time_value_minus, border_radius=3)

            # boutton quitter
            if self.leave_button_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (60, 60, 60), self.leave_button_back)

            self.screen.blit(self.leave_button_text, self.leave_button_text_rect)
            self.screen.blit(self.leave_button_icon, self.leave_button_icon_rect)

            # manuel d'utilisation
            if self.help_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (60, 60, 60), self.help_back)

            self.screen.blit(self.help_text, self.help_text_rect)
            self.screen.blit(self.help_icon, self.help_icon_rect)

        # menu droit
        pygame.draw.rect(self.screen, (60, 60, 60), self.students_list_background, border_radius=15)
        pygame.draw.rect(self.screen, (0, 0, 0), self.students_list_background, 5,  border_radius=15)
        self.screen.blit(self.students_list_title_text, self.students_list_title_text_rect)
        pygame.draw.rect(self.screen, (255, 255, 255), self.students_list_title_line, border_radius=30)

            # liste des élèves
        for index, student in enumerate(self.students_list.values()):
            y_difference = abs(self.scroll_bar_back.top - self.scroll_bar.top) * self.students_list_limit * self.students_list_space / self.scroll_bar_height
            if self.students_list_initial_y <= self.students_list_initial_y + index * self.students_list_space - y_difference + 30 <= self.students_list_initial_y + self.students_list_limit * self.students_list_space:
                student["card"][0].midleft = (self.students_list_background.left + 20, self.students_list_initial_y + index * self.students_list_space - y_difference)
                student["card"][2].midleft = (student["card"][0].midleft[0] + 15, self.students_list_initial_y + index * self.students_list_space - y_difference)
                pygame.draw.rect(self.screen, (50, 50, 50), pygame.Rect(student["card"][0].left, student["card"][0].top, student["card"][0].width, student["card"][0].height), border_radius=10)

                if student["card"][0].collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
                    self.students_list_following_index = index
                    self.students_list_following.center = student["card"][0].center
                    pygame.draw.rect(self.screen, (35, 35, 35), self.students_list_following, border_radius=10)

                    # bouttons de la liste des élèves
                    self.students_list_delete_0_rect.midright = (self.students_list_following.right - 10, self.students_list_following.midright[1])
                    self.students_list_delete_1_rect.center = self.students_list_delete_0_rect.center
                    if self.students_list_delete_0_rect.collidepoint((self.mouse_x, self.mouse_y)) and not self.scroll_bar_grabbing:
                        self.screen.blit(self.students_list_delete_1, self.students_list_delete_1_rect)
                    else:
                        self.screen.blit(self.students_list_delete_0, self.students_list_delete_0_rect)

                    self.students_list_edit_0_rect.midright = (self.students_list_delete_0_rect.left - 10, self.students_list_delete_0_rect.midleft[1])
                    self.students_list_edit_1_rect.center = self.students_list_edit_0_rect.center
                    if self.students_list_edit_0_rect.collidepoint((self.mouse_x, self.mouse_y)) and not self.scroll_bar_grabbing:
                        self.screen.blit(self.students_list_edit_1, self.students_list_edit_1_rect)
                    else:
                        self.screen.blit(self.students_list_edit_0, self.students_list_edit_0_rect)
                self.screen.blit(student["card"][1], student["card"][2])

            # rectangles pour masquer la disparition des cards
        pygame.draw.rect(self.screen, (60, 60, 60), pygame.Rect(self.students_list_title_line.left - 15, self.students_list_title_line.bottom + 9, self.students_list_background_width - 50, 30))
        pygame.draw.rect(self.screen, (60, 60, 60), pygame.Rect(self.students_list_title_line.left - 15, self.students_list_title_line.bottom + self.students_list_limit * self.students_list_space + 25, self.students_list_background_width - 50, 30))

            # affichage de la barre de défilement
        self.scroll_bar_height = self.scroll_bar_height_max / max(len(self.students_list) / self.students_list_limit, 1)

        if self.scroll_bar_grabbing and self.scroll_bar_y != self.mouse_y + self.scroll_bar_delta:
            self.scroll_bar_y = min(max(self.mouse_y + self.scroll_bar_delta, self.scroll_bar_back.top),self.scroll_bar_back.bottom + (1 if self.scroll_bar_height != self.scroll_bar_height_max else 0) - self.scroll_bar_height)
        self.scroll_bar = pygame.Rect(0, 0, self.scroll_bar_width, self.scroll_bar_height)
        self.scroll_bar.midtop = (self.scroll_bar_back.midtop[0], self.scroll_bar_y)

        pygame.draw.rect(self.screen, (250, 250, 250), self.scroll_bar_back, border_radius=5)

        if self.scroll_bar_grabbing:
            pygame.draw.rect(self.screen, (100, 100, 100), self.scroll_bar, border_radius=5)
        else:
            pygame.draw.rect(self.screen, (125, 125, 125), self.scroll_bar, border_radius=5)

            # ligne de séparation
        pygame.draw.rect(self.screen, (255, 255, 255), self.separation_line, border_radius=30)

            # boutton d'ajout
        if self.add_button_rect.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
            pygame.draw.rect(self.screen, (70, 70, 70), self.add_button_back, border_radius=10)
        self.screen.blit(self.add_button, self.add_button_rect)

            # boutton d'importation
        if self.import_button_rect.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
            pygame.draw.rect(self.screen, (70, 70, 70), self.import_button_back, border_radius=10)
        self.screen.blit(self.import_button, self.import_button_rect)

            # boutton d'exportation
        if self.export_button_rect.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
            pygame.draw.rect(self.screen, (70, 70, 70), self.export_button_back, border_radius=10)
        self.screen.blit(self.export_button, self.export_button_rect)

        if self.add_input_box_show:
            pygame.draw.rect(self.screen, (255, 255, 255), self.add_input_box, border_radius=5)
            pygame.draw.rect(self.screen, (0, 0, 0), self.add_input_box, 3, border_radius=5)
            pygame.draw.polygon(self.screen, (255, 255, 255), ((self.add_input_box.midbottom[0] - 8, self.add_input_box.midbottom[1] - 3), (self.add_input_box.midbottom[0] + 8, self.add_input_box.midbottom[1] - 3), (self.add_button_rect.midtop[0], self.add_button_rect.midtop[1] + 5)))

            if pygame.time.get_ticks() - self.add_input_box_cooldown >= 500 and self.add_input_box_active:
                self.add_input_box_cursor = not self.add_input_box_cursor
                self.add_input_box_cooldown = pygame.time.get_ticks()

            self.add_input_box_text = self.add_input_box_font.render(self.add_input_box_content[self.add_input_box_limit:] + ("|" if self.add_input_box_cursor else ""), 1, (0, 0, 0))

            if self.add_input_box_content != "" or self.add_input_box_active:
                self.screen.blit(self.add_input_box_text, self.add_input_box_text_rect)
            else:
                self.screen.blit(self.add_input_box_font.render("Entrer un nom", 1, (80, 80, 80)), self.add_input_box_text_rect)

            # boutton de génération
        if self.generate_button_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_showing:
            resized = self.generate_button_back.inflate(5, 5)
            resized.center = self.generate_button_back.center
            pygame.draw.rect(self.screen, (50, 200, 50), resized, border_radius=15)
            pygame.draw.rect(self.screen, (0, 0, 0), resized, 5, border_radius=15)
            resized = pygame.transform.scale(self.generate_button_text, (self.generate_button_text.get_width() + 5, self.generate_button_text.get_height() + 5))
            self.screen.blit(resized, resized.get_rect(center=self.generate_button_text_rect.center))
        else:
            pygame.draw.rect(self.screen, (50, 150, 50), self.generate_button_back, border_radius=15)
            pygame.draw.rect(self.screen, (0, 0, 0), self.generate_button_back, 5, border_radius=15)
            self.screen.blit(self.generate_button_text, self.generate_button_text_rect)

        self.screen.blit(self.matching_rate_text, self.matching_rate_text_rect)
        self.screen.blit(self.matching_rate_value, self.matching_rate_value_rect)

        # overflow
        if self.students_list_overflow_cnt > 0:
            if pygame.time.get_ticks() - self.students_list_overflow_cooldown >= 500:
                self.students_list_overflow_cnt -= 1
                self.students_list_overflow_cooldown = pygame.time.get_ticks()

            elif self.students_list_overflow_cnt % 2 == 0:
                self.screen.blit(self.students_list_overflow_text_back, self.students_list_overflow_text_back_rect)
                self.screen.blit(self.students_list_overflow_text, self.students_list_overflow_text_rect)

        # erreur de chargement
        elif self.load_error_showing:
            if self.load_error_alpha < 255 and pygame.time.get_ticks() - self.load_error_timer >= 10 and not self.load_error_down:
                self.load_error_alpha = min(self.load_error_alpha + 8, 255)
                self.load_error_timer = pygame.time.get_ticks()
            elif self.load_error_alpha > 0 and pygame.time.get_ticks() - self.load_error_timer >= 10 and self.load_error_down:
                self.load_error_alpha = max(self.load_error_alpha - 8, 0)
                self.load_error_timer = pygame.time.get_ticks()
            elif self.load_error_alpha == 255 and pygame.time.get_ticks() - self.load_error_timer >= 1000:
                self.load_error_down = True
            elif self.load_error_alpha == 0 and pygame.time.get_ticks() - self.load_error_timer >= 200:
                self.load_error_showing = False

            self.load_error_text.set_alpha(self.load_error_alpha)
            self.screen.blit(self.load_error_text, self.load_error_text_rect)

        # erreur de permission
        elif self.permission_error_showing:
            if self.permission_error_alpha < 255 and pygame.time.get_ticks() - self.permission_error_timer >= 10 and not self.permission_error_down:
                self.permission_error_alpha = min(self.permission_error_alpha + 8, 255)
                self.permission_error_timer = pygame.time.get_ticks()
            elif self.permission_error_alpha > 0 and pygame.time.get_ticks() - self.permission_error_timer >= 10 and self.permission_error_down:
                self.permission_error_alpha = max(self.permission_error_alpha - 8, 0)
                self.permission_error_timer = pygame.time.get_ticks()
            elif self.permission_error_alpha == 255 and pygame.time.get_ticks() - self.permission_error_timer >= 1000:
                self.permission_error_down = True
            elif self.permission_error_alpha == 0 and pygame.time.get_ticks() - self.permission_error_timer >= 200:
                self.permission_error_showing = False

            self.permission_error_text.set_alpha(self.permission_error_alpha)
            self.screen.blit(self.permission_error_text, self.permission_error_text_rect)

        # palcement manuel
        if self.edition_manual_placement_placing:
            self.screen.blit(self.edition_manual_placement_notif_text, self.edition_manual_placement_notif_text_rect)

        # notification de sauvegarde
        elif self.save_showing:
            if self.save_alpha < 255 and pygame.time.get_ticks() - self.save_timer >= 10 and not self.save_down:
                self.save_alpha = min(self.save_alpha + 8, 255)
                self.load_error_timer = pygame.time.get_ticks()
            elif self.save_alpha > 0 and pygame.time.get_ticks() - self.save_timer >= 10 and self.save_down:
                self.save_alpha = max(self.save_alpha - 8, 0)
                self.save_timer = pygame.time.get_ticks()
            elif self.save_alpha == 255 and pygame.time.get_ticks() - self.save_timer >= 1000:
                self.save_down = True
            elif self.save_alpha == 0 and pygame.time.get_ticks() - self.save_timer >= 200:
                self.save_showing = False

            self.save_text.set_alpha(self.save_alpha)
            self.screen.blit(self.save_text, self.save_text_rect)

        if self.edition_showing:
            # background
            pygame.draw.rect(self.screen, (50, 50, 50), self.edition_background, border_radius=30)
            pygame.draw.rect(self.screen, (10, 10, 10), self.edition_background, 8, border_radius=30)

            # close
            if self.edition_close_button_rect.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (240, 0, 0), self.edition_close_back, border_radius=30)
            else:
                pygame.draw.rect(self.screen, (30, 30, 30), self.edition_close_back, border_radius=30)
            self.screen.blit(self.edition_close_button, self.edition_close_button_rect)

            # title
            self.screen.blit(self.edition_title, self.edition_title_rect)

            # alone
            self.screen.blit(self.edition_alone_text, self.edition_alone_text_rect)
            if ((self.edition_alone_button[0] - self.mouse_x)**2 + (self.edition_alone_button[1] - self.mouse_y)**2)**0.5 <= 18:
                pygame.draw.circle(self.screen, (85, 85, 85), self.edition_alone_button, 18)
            else:
                pygame.draw.circle(self.screen, (100, 100, 100), self.edition_alone_button, 18)
            pygame.draw.circle(self.screen, (0, 0, 0), self.edition_alone_button, 18, 2)
            if self.students_list[self.edition_student_1]["alone"]:
                pygame.draw.circle(self.screen, (240, 240, 240), self.edition_alone_button, 13)
                pygame.draw.circle(self.screen, (0, 0, 0), self.edition_alone_button, 13, 1)

            # board_distance
            self.screen.blit(self.edition_board_distance_text, self.edition_board_distance_text_rect)
            pygame.draw.rect(self.screen, (25, 25, 25), self.edition_board_distance_back, border_radius=15)
            value = self.edition_value_font.render(self.edition_board_distance_values[self.students_list[self.edition_student_1]["board_distance"]], 1, (255, 255, 255))
            self.screen.blit(value, value.get_rect(center=self.edition_board_distance_back.center))

            if self.edition_board_distance_minus_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (80, 80, 80), self.edition_board_distance_minus_back, border_top_left_radius=15, border_bottom_left_radius=15)
            else:
                pygame.draw.rect(self.screen, (15, 15, 15), self.edition_board_distance_minus_back, border_top_left_radius=15, border_bottom_left_radius=15)
            pygame.draw.rect(self.screen, (255, 255, 255), self.edition_board_distance_minus, border_radius=2)

            if self.edition_board_distance_plus_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (80, 80, 80), self.edition_board_distance_plus_back, border_top_right_radius=15, border_bottom_right_radius=15)
            else:
                pygame.draw.rect(self.screen, (15, 15, 15), self.edition_board_distance_plus_back, border_top_right_radius=15, border_bottom_right_radius=15)
            pygame.draw.rect(self.screen, (255, 255, 255), self.edition_board_distance_plus_1, border_radius=2)
            pygame.draw.rect(self.screen, (255, 255, 255), self.edition_board_distance_plus_2, border_radius=2)

            # placement manuel
            if self.edition_manual_placement_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (150, 150, 150), self.edition_manual_placement_back, border_radius=15)
            else:
                pygame.draw.rect(self.screen, (200, 200, 200), self.edition_manual_placement_back, border_radius=15)
            pygame.draw.rect(self.screen, (0, 0, 0), self.edition_manual_placement_back, 5, border_radius=15)
            self.screen.blit(self.edition_manual_placement_text, self.edition_manual_placement_text_rect)

            # bonds

                # student_1
            self.screen.blit(self.edition_student_1_text, self.edition_student_1_text_rect)
            pygame.draw.rect(self.screen, (100, 100, 100), self.edition_student_1_back, border_radius=5)
            pygame.draw.rect(self.screen, (0, 0, 0), self.edition_student_1_back, 3, border_radius=5)
            self.screen.blit(self.edition_student_1_value, self.edition_student_1_value_rect)

                # student_2
            self.screen.blit(self.edition_student_2_text, self.edition_student_2_text_rect)

                    # liste déroulante
            hitting_any = False
            if self.edition_student_2_menu_showing:
                pygame.draw.rect(self.screen, (220, 220, 220), self.edition_student_2_menu_back)

                self.edition_student_2_menu_students_back.bottom = self.edition_student_2_menu_back.top - (abs(self.edition_student_2_menu_scroll_bar_back.top - self.edition_student_2_menu_scroll_bar.top) * 6 * self.edition_student_2_menu_students_back.height / self.edition_student_2_menu_scroll_bar_height) + 1
                for student in self.students_list.keys():
                    if student != self.edition_student_1 and student != self.edition_student_2:
                        self.edition_student_2_menu_students_back.top = self.edition_student_2_menu_students_back.bottom
                        if self.edition_student_2_menu_students_back.bottom > self.edition_student_2_menu_back.top and self.edition_student_2_menu_students_back.top < self.edition_student_2_menu_back.bottom:
                            if self.edition_student_2_menu_students_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_student_2_back.collidepoint((self.mouse_x, self.mouse_y)) and not self.edition_student_2_menu_overfill.collidepoint((self.mouse_x, self.mouse_y)) and self.edition_student_2_menu_showing:
                                self.edition_student_2_menu_following = student
                                hitting_any = True
                                pygame.draw.rect(self.screen, (180, 180, 180), self.edition_student_2_menu_students_back)
                            pygame.draw.rect(self.screen, (0, 0, 0), self.edition_student_2_menu_students_back, 1)
                            text, text_rect = self.truncation(student, (0, 0, 0), self.edition_value_font, self.edition_student_2_menu_students_back.width - 20)
                            text_rect.midleft = (self.edition_student_2_menu_students_back.midleft[0] + 10, self.edition_student_2_menu_students_back.midleft[1])
                            self.screen.blit(text, text_rect)

                    # barre de défilement de la liste déroulante
                if self.edition_student_2_menu_scroll_bar_grabbing and self.scroll_bar_y != self.mouse_y + self.scroll_bar_delta:
                    self.edition_student_2_menu_scroll_bar_y = min(max(self.mouse_y + self.edition_student_2_menu_scroll_bar_delta, self.edition_student_2_menu_scroll_bar_back.top), self.edition_student_2_menu_scroll_bar_back.bottom - self.edition_student_2_menu_scroll_bar_height)

                self.edition_student_2_menu_scroll_bar.midtop = (self.edition_student_2_menu_scroll_bar_back.midtop[0], self.edition_student_2_menu_scroll_bar_y)
                pygame.draw.rect(self.screen, (250, 250, 250), self.edition_student_2_menu_scroll_bar_back)
                if self.edition_student_2_menu_scroll_bar_grabbing:
                    pygame.draw.rect(self.screen, (100, 100, 100), self.edition_student_2_menu_scroll_bar)
                else:
                    pygame.draw.rect(self.screen, (125, 125, 125), self.edition_student_2_menu_scroll_bar)

                pygame.draw.rect(self.screen, (0, 0, 0), self.edition_student_2_menu_back, 1)
                pygame.draw.rect(self.screen, (50, 50, 50), self.edition_student_2_menu_overfill)
            if not hitting_any:
                self.edition_student_2_menu_following = ""

                    # boutton d'ouverture
            if self.edition_student_2_back.collidepoint((self.mouse_x, self.mouse_y)):
                pygame.draw.rect(self.screen, (80, 80, 80), self.edition_student_2_back, border_radius=5)
            else:
                pygame.draw.rect(self.screen, (100, 100, 100), self.edition_student_2_back, border_radius=5)
            pygame.draw.rect(self.screen, (0, 0, 0), self.edition_student_2_back, 3, border_radius=5)
            self.screen.blit(self.edition_student_2_value, self.edition_student_2_value_rect)
            if self.edition_student_2_menu_showing:
               pygame.draw.polygon(self.screen, (255, 255, 255), self.edition_student_2_triangle[1])
            else:
                pygame.draw.polygon(self.screen, (255, 255, 255), self.edition_student_2_triangle[0])

                # proximité
            self.screen.blit(self.edition_proximity_text, self.edition_proximity_text_rect)
            for color, value in self.edition_proximity_values.items():
                pygame.draw.circle(self.screen, value[2], (value[0], value[1]), 18)
                pygame.draw.circle(self.screen, (0, 0, 0), (value[0], value[1]), 18, 2)
                if self.students_list[self.edition_student_1].get("bonds").get(self.edition_student_2) == color:
                    pygame.draw.circle(self.screen, (255, 255, 255), (value[0], value[1]), 22, 4)
                    pygame.draw.circle(self.screen, (0, 0, 0), (value[0], value[1]), 23, 1)
                elif self.edition_student_2 not in list(self.students_list[self.edition_student_1].get("bonds")) and color == "green" and self.edition_student_2 != " . . .":
                    pygame.draw.circle(self.screen, (255, 255, 255), (value[0], value[1]), 22, 4)
                    pygame.draw.circle(self.screen, (0, 0, 0), (value[0], value[1]), 23, 1)

    def create_room(self, cols, space):
        room = []
        first = cols.pop(0)

        for row in range(self.room_row):
            row = [1 for _ in range(first)]
            for col in cols:
                row.extend([0 for _ in range(space)])
                row.extend([1 for _ in range(col)])
            room.append(row)

        self.room_names = [["" for _ in range(len(room[0]))] for _ in range(len(room))]
        self.room_texts = [[None for _ in range(len(room[0]))] for _ in range(len(room))]
        classroom_sit_width = min((self.classroom_border.width - 16) / len(room[0]), 180)
        classroom_sit_height = min((self.classroom_border.height - 176) / (2 * self.room_row), 100)
        self.classroom_sit = pygame.Rect(0, 0, min(classroom_sit_width, classroom_sit_height * 2), min(classroom_sit_height, classroom_sit_width / 2))
        self.classroom_sit_initial_x = (self.classroom_border.left + 8 + (self.classroom_border.width - 16 - (len(room[0]) * self.classroom_sit.width)) / 2)
        self.classroom_sit_initial_y = (self.classroom_border.top + 158 + (self.classroom_border.height - 125 - (2 * self.room_row * self.classroom_sit.height)) / 2)

        return room

    def new_student(self, name):
        background = pygame.Rect(0, 0, self.students_list_background_width - 80, 40)
        text, text_rect = self.truncation(name, (255, 255, 255), self.students_list_font, 130)

        return background, text, text_rect

    def student_sit(self, name):
        text, text_rect = self.truncation(name, (0, 0, 0), pygame.font.Font(get_path("assets/fonts/students_sit.ttf"), min(int(self.classroom_sit.height * 0.5), int(self.classroom_sit.width * 0.20))), self.classroom_sit.width - 20)

        return [text, text_rect]

    # fonction permettant de tronquer un texte
    @staticmethod
    def truncation(content, color, font, max_width):
        text = font.render(content, 1, color)

        if text.get_width() > max_width:
            left, right = 0, len(content)
            while left < right:
                mid = (left + right) // 2
                truncated_text = content[:mid] + "."
                if font.render(truncated_text, 1, color).get_width() > max_width:
                    right = mid  # réduit la taille du texte
                else:
                    left = mid + 1  # essaye un texte plus long

            content = content[:right - 1] + "."  # assure que le dernier essai tient bien dans max_width

        # Rendre le texte tronqué
        text = font.render(content, 1, color)
        text_rect = text.get_rect()

        return text, text_rect

    def changin_bond(self, color):
        self.students_list[self.edition_student_1]["bonds"][self.edition_student_2] = color
        self.students_list[self.edition_student_2]["bonds"][self.edition_student_1] = color

    def calc_max_value(self, students_list):
        max_value = 0
        for student in students_list.values():
            if student["alone"]:
                max_value += self.rewards["alone"]

            if student["board_distance"] > 0:
                max_value += self.rewards["board_distance"]

            for bond in student["bonds"].values():
                if bond == "blue":
                    max_value += self.rewards[bond] / 2
                else:
                    max_value -= self.rewards[bond] / 2

        return max_value

    def generate(self):
        self.room_names = [["" for _ in range(len(self.room[0]))] for _ in range(len(self.room))]
        self.room_texts = [[None for _ in range(len(self.room[0]))] for _ in range(len(self.room))]

        max_value = self.calc_max_value(self.students_list)

        best_value = float("-inf")
        students_list = []
        for _ in range(100):
            students_list = list(self.students_list.keys())
            room_names = [row[:] for row in self.room_names]

            for row in range(len(self.room)):
                for col in range(len(self.room[0])):
                    if self.room[row][col] == 1 and students_list:
                        student = students_list.pop(random.randint(0, len(students_list) - 1))
                        room_names[row][col] = student
                    elif not students_list:
                        break
                if not students_list:
                    break

            value = self.evaluate(room_names)
            if value > best_value:
                best_value = value
                self.room_names = [row[:] for row in room_names]

        initial_time = pygame.time.get_ticks()
        cnt = 0
        while pygame.time.get_ticks() - initial_time < self.testing_time * 1000 and best_value < max_value:
            if 1000 < pygame.time.get_ticks() - initial_time < 1005:
                self.screen.blit(self.generating_background, (0, 0))
                self.screen.blit(self.generating_title, self.generating_title_rect)
                self.screen.blit(self.generating_text, self.generating_text_rect)
                self.screen_resized.blit(pygame.transform.scale(self.screen, (self.screen_resized.get_width(), self.screen_resized.get_height())), (0, 0))
                pygame.display.update()
            cnt += 1
            room_names = [row[:] for row in self.room_names]

            rotate_0 = None
            valid_pos = [(i, j) for i in range(len(self.room)) for j in range(len(self.room[i])) if self.room[i][j] == 1]
            if valid_pos:
                rotate_0 = random.choice(valid_pos)
            name_save = room_names[rotate_0[0]][rotate_0[1]]

            if rotate_0:
                rotate_1 = None
                valid_pos = [(i, j) for i in range(len(room_names)) for j in range(len(room_names[i])) if room_names[i][j] != "" and room_names[i][j] != name_save]
                if valid_pos:
                    rotate_1 = random.choice(valid_pos)

                if rotate_1:
                    room_names[rotate_0[0]][rotate_0[1]] = room_names[rotate_1[0]][rotate_1[1]]
                    room_names[rotate_1[0]][rotate_1[1]] = name_save

                    value = self.evaluate(room_names)
                    if value > best_value:
                        self.room_names = room_names.copy()
                        best_value = value

        for row in range(len(self.room_names)):
            for col in range(len(self.room_names[0])):
                if self.room_names[row][col] != "":
                    student_name = self.room_names[row][col]
                    self.room_texts[row][col] = self.student_sit(student_name)

        if max_value > 0:
            self.matching_rate = round(100 * best_value / max_value)
        else:
            self.matching_rate = 100
        print("Nombre de mutations :", cnt)
        self.matching_rate_value = self.matching_rate_font.render(f"{int(self.matching_rate)}%", 1, self.matching_rate_colors[self.matching_rate])
        self.matching_rate_value_rect = self.matching_rate_value.get_rect(midleft=(self.matching_rate_text_rect.right + 10, self.matching_rate_text_rect.centery))
        if len(students_list) > 0:
            self.students_list_overflow_cnt = 9

    def evaluate(self, room_names):
        score = 0
        already_counted = []
        for row in range(len(room_names)):
            for col in range(len(room_names[0])):

                name = room_names[row][col]
                if name != "":
                    if self.students_list[name]["alone"]:
                        if col == 0 or col == len(self.room[0]) -1:
                            if room_names[row][min(col + 1, len(self.room[0]) -1)] == "" or room_names[row][max(col - 1, 0)] == "":
                                score += self.rewards["alone"]
                        else:
                            if room_names[row][min(col + 1, len(self.room[0]) -1)] == "" and room_names[row][max(col - 1, 0)] == "":
                                score += self.rewards["alone"]

                    if self.students_list[name]["board_distance"] > 0:
                        if self.students_list[name]["board_distance"] == 1 and row <= max(0, len(self.room) // 3 - 1):
                            score += self.rewards["board_distance"]
                        elif self.students_list[name]["board_distance"] == 2 and max(0, len(self.room) // 3 - 1) < row <= max(1, len(self.room) * 2 // 3 - 1):
                            score += self.rewards["board_distance"]
                        elif self.students_list[name]["board_distance"] == 3 and max(1, len(self.room) * 2 // 3 - 1) < row:
                            score += self.rewards["board_distance"]

                    if self.students_list[name]["bonds"]:
                        for other_name, bond in self.students_list[name]["bonds"].items():
                            if (other_name, name) not in already_counted:
                                if bond == "blue":
                                    if room_names[row][min(col + 1, len(self.room[0]) - 1)] == other_name or room_names[row][max(col - 1, 0)] == other_name:
                                        score += self.rewards[bond]
                                    else:
                                        rows = room_names[max(0, row - 1): min(len(self.room), row + 2)]
                                        plage = [sub_row[max(0, col - 1): min(len(sub_row), col + 2)] for sub_row in rows]
                                        if any(other_name in sub_plage for sub_plage in plage) or room_names[row][min(col + 2, len(self.room[0]) - 1)] == other_name or room_names[row][max(col - 2, 0)] == other_name:
                                            score += self.rewards[bond] / 2
                                else:
                                    rows = room_names[max(0, row - 1): min(len(self.room), row + 2)]
                                    plage = [sub_row[max(0, col - 1): min(len(sub_row), col + 2)] for sub_row in rows]
                                    if not any(other_name in sub_plage for sub_plage in plage) and room_names[row][min(col + 2, len(self.room[0]) - 1)] != other_name and room_names[row][max(col - 2, 0)] != other_name:
                                        score -= self.rewards[bond]

                                    elif room_names[row][min(col + 1, len(room_names[0]) - 1)] != other_name and room_names[row][max(col - 1, 0)] != other_name:
                                        score -= self.rewards[bond] / 2

                                already_counted.append((name, other_name))
        return score

    def do_col_sizes(self):
        self.col_sizes = []
        for _, size in enumerate(self.room_col):
            text = self.room_editor_text_font.render(f"- N° {len(self.col_sizes) + 1} : ", 1, (255, 255, 255))
            text_rect = text.get_rect(midleft=(40, self.room_editor_title_line.bottom + 200 + 50 * len(self.col_sizes)))
            value = self.room_editor_text_font.render(str(size), 1, (255, 255, 255))
            value_rect = value.get_rect(center=(self.sidebar_width_max * 0.7, text_rect.center[1] + 2))
            value_add_back = pygame.Rect(0, 0, 35, 35)
            value_add_back.center = (value_rect.center[0] + 50, value_rect.center[1])
            value_add_0 = pygame.Rect(0, 0, 20, 3)
            value_add_0.center = value_add_back.center
            value_add_1 = pygame.Rect(0, 0, 3, 20)
            value_add_1.center = value_add_back.center
            value_minus_back = pygame.Rect(0, 0, 35, 35)
            value_minus_back.center = (value_rect.center[0] - 50, value_rect.center[1])
            value_minus = pygame.Rect(0, 0, 20, 3)
            value_minus.center = value_minus_back.center
            self.col_sizes.append([text, text_rect, value, value_rect, value_add_back, value_add_0, value_add_1, value_minus_back, value_minus])

    # fonction de sauvegarde
    def save(self):
        savable_students_list = {}
        for student in self.students_list.keys():
            savable_students_list[student] = {}
            for key in self.students_list[student].keys():
                if key == "card":
                    savable_students_list[student][key] = None
                else:
                    savable_students_list[student][key] = self.students_list[student][key]
        try:
            with open(self.students_list_filename, "w") as exported_list:
                json.dump(savable_students_list, exported_list, indent=4)
            self.save_showing = True
            self.save_timer = pygame.time.get_ticks()
            self.save_down = False

        except json.JSONDecodeError as e:
            print("Erreur de sauvegarde dans le JSON", e)

        except PermissionError as e:
            print("Erreur de permission", e)
            self.permission_error_showing = True
            self.permission_error_timer = pygame.time.get_ticks()
            self.permission_error_down = False

    # fonction de chargement
    def load(self):
        try:
            with open(self.students_list_filename, "r") as imported_list:
                self.students_list = json.load(imported_list)

                for student in self.students_list.keys():
                    self.students_list[student]["card"] = self.new_student(student)

        except json.JSONDecodeError as e:
            print("Erreur de chargement dans le JSON", e)

        except FileNotFoundError as e:
            print(f"Erreur : {e}")
            self.load_error_showing = True
            self.load_error_timer = pygame.time.get_ticks()
            self.load_error_down = False

        except PermissionError as e:
            print("Erreur de permission", e)
            self.permission_error_showing = True
            self.permission_error_timer = pygame.time.get_ticks()
            self.permission_error_down = False

class_seeting = Plan()
class_seeting.start()