# Bastionary CLI Tutorial

## Table of Contents
### Prerequisites
* Install Node.js, NPM, and the CLI tool
* Set up a local environment

### Step 1: Install CLI Tool
* Clone the repository: `git clone https://github.com/your-username/bastionary.git`
* Install dependencies with NPM: `npm install`
* Install the CLI tool with Yarn: `yarn add bastionary-cli`

### Step 2: Authenticate with Bastionary
* Create a new file called `config.json` in the root directory with the following content:
{
  "token": "your_bastionary_token"
}
* Replace `your_bastionary_token` with the actual token you received from the Bastionary team
* Run the following command to authenticate with Bastionary: `bastionary auth`

### Step 3: Create minimalist app
* Run the following command to create a new project with the CLI tool: `bastionary create app my_app`
* Replace `my_app` with the name of your project

### Step 4: Define a new route
* Run the following command to define a new route for your app: `bastionary route add /users GET`
* This will create a new route at the root URL `/users` that responds to GET requests

### Step 5: Define a controller action
* Run the following command to define a new controller action for the `/users` route: `bastionary action add /users GET usersController.getUser`
* Replace `usersController` with the name of your controller file

### Step 6: Define a model
* Run the following command to define a new model for the `/users` route: `bastionary model add User`
* Replace `User` with the name of your model file

### Step 7: Test the app
* Run the following command to test the app: `bastionary test`
* Open a web browser and navigate to `http://localhost:3000/users` to test the response
