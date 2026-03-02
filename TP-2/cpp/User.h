#ifndef USER_H
#define USER_H

#include <string>
#include <vector>
#include <iostream>
#include "Workstation.h"

class User {
private:
    int         id;
    std::string login;
    std::string password;
    std::string firstName;
    std::string lastName;
    std::string email;
    std::string role;
    std::vector<Workstation*> workstations; // association 1 -- 0..*

public:
    // Constructeur
    User(int id, const std::string& login, const std::string& password,
         const std::string& firstName, const std::string& lastName,
         const std::string& email,    const std::string& role);

    // Getters
    int         getId()        const;
    std::string getLogin()     const;
    std::string getPassword()  const;
    std::string getFirstName() const;
    std::string getLastName()  const;
    std::string getEmail()     const;
    std::string getRole()      const;
    const std::vector<Workstation*>& getWorkstations() const;

    // Setters
    void setPassword(const std::string& password);
    void setEmail(const std::string& email);
    void setRole(const std::string& role);

    // Gestion de l'association
    void addWorkstation(Workstation* ws);
    void removeWorkstation(Workstation* ws);

    // Affichage
    friend std::ostream& operator<<(std::ostream& os, const User& u);
};

#endif // USER_H
